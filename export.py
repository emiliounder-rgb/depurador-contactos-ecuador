from __future__ import annotations

from copy import copy
from io import BytesIO

import pandas as pd


def dataframe_to_excel(df: pd.DataFrame, sheet_name: str) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
        _format_sheet(writer, sheet_name, df)
    return output.getvalue()


def build_report_workbook(
    final_contacts: pd.DataFrame,
    summary: dict,
    invalid_rows: pd.DataFrame,
    duplicates: pd.DataFrame,
) -> bytes:
    output = BytesIO()
    summary_df = pd.DataFrame(
        [
            {"INDICADOR": key, "VALOR": value}
            for key, value in summary.items()
            if key != "archivos_sin_nombre"
        ]
    )
    if summary.get("archivos_sin_nombre"):
        summary_df.loc[len(summary_df)] = {
            "INDICADOR": "archivos_sin_nombre",
            "VALOR": ", ".join(summary["archivos_sin_nombre"]),
        }

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        final_contacts.to_excel(writer, index=False, sheet_name="SALIDA_FINAL")
        summary_df.to_excel(writer, index=False, sheet_name="RESUMEN")
        invalid_rows.to_excel(writer, index=False, sheet_name="DEPURADOS")
        duplicates.to_excel(writer, index=False, sheet_name="DUPLICADOS")

        for sheet_name, df in {
            "SALIDA_FINAL": final_contacts,
            "RESUMEN": summary_df,
            "DEPURADOS": invalid_rows,
            "DUPLICADOS": duplicates,
        }.items():
            _format_sheet(writer, sheet_name, df)

    return output.getvalue()


def _format_sheet(writer: pd.ExcelWriter, sheet_name: str, df: pd.DataFrame) -> None:
    worksheet = writer.sheets[sheet_name]

    for col_num, value in enumerate(df.columns.values):
        cell = worksheet.cell(row=1, column=col_num + 1)
        cell.value = value
        font = copy(cell.font)
        font.bold = True
        fill = copy(cell.fill)
        fill.fill_type = "solid"
        fill.fgColor = "E9EEF5"
        cell.font = font
        cell.fill = fill
        max_width = max([len(str(value))] + [len(str(item)) for item in df[value].head(200).fillna("")])
        column_letter = cell.column_letter
        worksheet.column_dimensions[column_letter].width = min(max(max_width + 2, 12), 42)

    if not df.empty:
        worksheet.auto_filter.ref = worksheet.dimensions
    worksheet.freeze_panes = "A2"
