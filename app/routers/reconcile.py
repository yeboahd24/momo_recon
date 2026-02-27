from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.models.report import ReconciliationSummary
from app.parsers.momo_csv import parse_momo_csv
from app.parsers.momo_manual import parse_momo_manual
from app.parsers.momo_sms import parse_momo_sms
from app.parsers.sales import parse_sales_file
from app.services.reconciler import reconcile
from app.services.report_builder import build_report, compute_summary

router = APIRouter(prefix="/api/v1")

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB


async def _read_upload(upload: UploadFile, label: str) -> bytes:
    data = await upload.read()
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail=f"{label} exceeds 5MB limit")
    return data


async def _process_reconciliation(
    sales_file: UploadFile,
    momo_format: str,
    momo_file: UploadFile | None = None,
    momo_manual: str | None = None,
):
    # Parse sales
    try:
        sales_bytes = await _read_upload(sales_file, "Sales file")
        sales_txns = parse_sales_file(sales_bytes, sales_file.filename or "sales.csv")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse sales file: {e}")

    # Parse MoMo
    try:
        if momo_format == "csv":
            if not momo_file:
                raise HTTPException(status_code=400, detail="momo_file required for csv format")
            momo_bytes = await _read_upload(momo_file, "MoMo file")
            momo_txns = parse_momo_csv(momo_bytes)
        elif momo_format == "sms_xml":
            if not momo_file:
                raise HTTPException(status_code=400, detail="momo_file required for sms_xml format")
            momo_bytes = await _read_upload(momo_file, "MoMo file")
            momo_txns = parse_momo_sms(momo_bytes)
        elif momo_format == "manual":
            if not momo_manual:
                raise HTTPException(status_code=400, detail="momo_manual required for manual format")
            momo_txns = parse_momo_manual(momo_manual)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown momo_format: {momo_format}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse MoMo data: {e}")

    result = reconcile(momo_txns, sales_txns)
    return result, momo_txns, sales_txns


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/reconcile")
async def reconcile_endpoint(
    sales_file: UploadFile = File(...),
    momo_format: str = Form(...),
    momo_file: UploadFile | None = File(None),
    momo_manual: str | None = Form(None),
):
    result, momo_txns, sales_txns = await _process_reconciliation(
        sales_file, momo_format, momo_file, momo_manual,
    )
    report_buf = build_report(result, momo_txns, sales_txns)
    return StreamingResponse(
        report_buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=reconciliation_report.xlsx"},
    )


@router.post("/preview", response_model=ReconciliationSummary)
async def preview_endpoint(
    sales_file: UploadFile = File(...),
    momo_format: str = Form(...),
    momo_file: UploadFile | None = File(None),
    momo_manual: str | None = Form(None),
):
    result, momo_txns, sales_txns = await _process_reconciliation(
        sales_file, momo_format, momo_file, momo_manual,
    )
    return compute_summary(result, momo_txns, sales_txns)
