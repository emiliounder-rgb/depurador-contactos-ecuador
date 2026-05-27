from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .normalization import clean_name, normalize_ecuador_mobile


FINAL_COLUMNS = ["NOMBRE Y APELLIDO", "NUMERO"]
INVALID_COLUMNS = ["ARCHIVO", "FILA", "NOMBRE", "NUMERO ORIGINAL", "MOTIVO DE EXCLUSION"]
DUPLICATE_COLUMNS = ["ARCHIVO", "FILA", "NOMBRE", "NUMERO NORMALIZADO"]


@dataclass(frozen=True)
class UploadedTable:
    filename: str
    dataframe: pd.DataFrame
    name_column: str | None
    phone_column: str | None


@dataclass(frozen=True)
class ProcessingResult:
    final_contacts: pd.DataFrame
    invalid_rows: pd.DataFrame
    duplicates: pd.DataFrame
    summary: dict


def process_tables(tables: list[UploadedTable], remove_duplicates: bool = True) -> ProcessingResult:
    valid_records: list[dict] = []
    invalid_records: list[dict] = []
    duplicate_records: list[dict] = []
    seen_numbers: set[str] = set()
    total_records = 0
    files_without_name: list[str] = []

    for table in tables:
        df = table.dataframe.dropna(how="all").copy()
        if table.name_column is None:
            files_without_name.append(table.filename)

        for index, row in df.iterrows():
            total_records += 1
            excel_row = int(index) + 2
            raw_name = row.get(table.name_column, "") if table.name_column else ""
            raw_phone = row.get(table.phone_column, "") if table.phone_column else ""
            name = clean_name(raw_name)
            normalized_phone, reason = normalize_ecuador_mobile(raw_phone)

            if reason:
                invalid_records.append(
                    {
                        "ARCHIVO": table.filename,
                        "FILA": excel_row,
                        "NOMBRE": name,
                        "NUMERO ORIGINAL": "" if pd.isna(raw_phone) else str(raw_phone),
                        "MOTIVO DE EXCLUSION": reason,
                    }
                )
                continue

            record = {"NOMBRE Y APELLIDO": name, "NUMERO": normalized_phone}

            if normalized_phone in seen_numbers:
                duplicate_records.append(
                    {
                        "ARCHIVO": table.filename,
                        "FILA": excel_row,
                        "NOMBRE": name,
                        "NUMERO NORMALIZADO": normalized_phone,
                    }
                )
                if remove_duplicates:
                    continue

            seen_numbers.add(normalized_phone)
            valid_records.append(record)

    final_df = pd.DataFrame(valid_records, columns=FINAL_COLUMNS)
    invalid_df = pd.DataFrame(invalid_records, columns=INVALID_COLUMNS)
    duplicate_df = pd.DataFrame(duplicate_records, columns=DUPLICATE_COLUMNS)

    summary = {
        "total_registros_encontrados": total_records,
        "total_registros_validos_exportados": len(final_df),
        "total_registros_depurados_numero_invalido": len(invalid_df),
        "total_duplicados_omitidos": len(duplicate_df) if remove_duplicates else 0,
        "archivos_sin_nombre": files_without_name,
    }

    return ProcessingResult(final_df, invalid_df, duplicate_df, summary)
