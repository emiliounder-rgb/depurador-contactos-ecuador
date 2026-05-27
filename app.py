from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.contact_cleaner.column_detection import detect_columns
from src.contact_cleaner.export import build_report_workbook, dataframe_to_excel
from src.contact_cleaner.processing import UploadedTable, process_tables


st.set_page_config(
    page_title="Depurador de contactos Ecuador",
    layout="wide",
)


st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem; max-width: 1180px;}
    div[data-testid="stMetric"] {
        border: 1px solid #e6e8ec;
        border-radius: 8px;
        padding: 12px 14px;
        background: #ffffff;
    }
    .small-note {color: #667085; font-size: 0.9rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


def read_excel_file(uploaded_file) -> pd.DataFrame:
    suffix = Path(uploaded_file.name).suffix.lower()
    engine = "xlrd" if suffix == ".xls" else "openpyxl"
    return pd.read_excel(uploaded_file, dtype=str, engine=engine)


def format_detection_label(value: str | None, confidence: float) -> str:
    if value is None:
        return "No detectada"
    if confidence >= 0.75:
        return f"{value} (alta confianza)"
    return f"{value} (revisar)"


def show_downloads(result) -> None:
    final_bytes = dataframe_to_excel(result.final_contacts, "SALIDA_FINAL")
    report_bytes = build_report_workbook(
        final_contacts=result.final_contacts,
        summary=result.summary,
        invalid_rows=result.invalid_rows,
        duplicates=result.duplicates,
    )

    col_a, col_b = st.columns(2)
    with col_a:
        st.download_button(
            "Descargar Excel final",
            data=final_bytes,
            file_name="contactos_limpios.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            disabled=result.final_contacts.empty,
        )
    with col_b:
        st.download_button(
            "Descargar reporte completo",
            data=report_bytes,
            file_name="reporte_depuracion_contactos.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )


def main() -> None:
    st.title("Depurador de contactos Ecuador")
    st.caption("Convierte bases Excel en una salida limpia con nombres y celulares ecuatorianos en formato +5939XXXXXXXX.")

    uploaded_files = st.file_uploader(
        "Sube archivos Excel",
        type=["xls", "xlsx"],
        accept_multiple_files=True,
        help="Puedes subir uno o varios archivos. La app intentara detectar automaticamente nombre y telefono.",
    )

    remove_duplicates = st.toggle("Eliminar duplicados por numero normalizado", value=True)

    tables: list[UploadedTable] = []
    selections: dict[str, tuple[str | None, str | None]] = {}

    if uploaded_files:
        st.subheader("Revision de columnas")
        st.write("Confirma las columnas detectadas. Si alguna no es correcta, seleccionala manualmente.")

        for index, uploaded_file in enumerate(uploaded_files):
            try:
                df = read_excel_file(uploaded_file)
            except Exception as exc:
                st.error(f"No se pudo leer {uploaded_file.name}: {exc}")
                continue

            df = df.dropna(how="all")
            detection = detect_columns(df)
            columns = list(df.columns)
            options = ["No usar"] + columns

            with st.expander(f"{uploaded_file.name} - {len(df)} registros encontrados", expanded=index == 0):
                col_1, col_2 = st.columns(2)
                with col_1:
                    st.caption("Nombre detectado")
                    st.write(format_detection_label(detection.name_column, detection.name_confidence))
                    default_name = detection.name_column if detection.name_column in columns and detection.name_confidence >= 0.55 else "No usar"
                    selected_name = st.selectbox(
                        "Columna de nombre",
                        options,
                        index=options.index(default_name),
                        key=f"name_{index}_{uploaded_file.name}",
                    )
                with col_2:
                    st.caption("Telefono detectado")
                    st.write(format_detection_label(detection.phone_column, detection.phone_confidence))
                    default_phone = detection.phone_column if detection.phone_column in columns and detection.phone_confidence >= 0.55 else "No usar"
                    selected_phone = st.selectbox(
                        "Columna de telefono",
                        options,
                        index=options.index(default_phone),
                        key=f"phone_{index}_{uploaded_file.name}",
                    )

                st.dataframe(df.head(10), use_container_width=True)

            name_column = None if selected_name == "No usar" else selected_name
            phone_column = None if selected_phone == "No usar" else selected_phone
            tables.append(UploadedTable(uploaded_file.name, df, name_column, phone_column))
            selections[uploaded_file.name] = (name_column, phone_column)

        missing_phone = [name for name, (_, phone) in selections.items() if phone is None]
        if missing_phone:
            st.warning("Selecciona una columna de telefono para: " + ", ".join(missing_phone))

        process_clicked = st.button(
            "Procesar archivos",
            type="primary",
            use_container_width=True,
            disabled=not tables or bool(missing_phone),
        )

        if process_clicked:
            result = process_tables(tables, remove_duplicates=remove_duplicates)

            if result.summary["archivos_sin_nombre"]:
                st.info(
                    "Algunos archivos no tienen columna de nombre seleccionada. "
                    "Se conservara el nombre vacio donde no exista: "
                    + ", ".join(result.summary["archivos_sin_nombre"])
                )

            st.subheader("Resumen")
            metric_a, metric_b, metric_c, metric_d = st.columns(4)
            metric_a.metric("Registros encontrados", result.summary["total_registros_encontrados"])
            metric_b.metric("Validos exportados", result.summary["total_registros_validos_exportados"])
            metric_c.metric("Invalidos depurados", result.summary["total_registros_depurados_numero_invalido"])
            metric_d.metric("Duplicados omitidos", result.summary["total_duplicados_omitidos"])

            show_downloads(result)

            tab_final, tab_invalid, tab_duplicates, tab_summary = st.tabs(
                ["Salida final", "Depurados", "Duplicados", "Resumen tecnico"]
            )
            with tab_final:
                st.dataframe(result.final_contacts.head(100), use_container_width=True)
            with tab_invalid:
                st.dataframe(result.invalid_rows.head(200), use_container_width=True)
            with tab_duplicates:
                st.dataframe(result.duplicates.head(200), use_container_width=True)
            with tab_summary:
                summary_df = pd.DataFrame(
                    [
                        {"INDICADOR": key, "VALOR": value}
                        for key, value in result.summary.items()
                        if key != "archivos_sin_nombre"
                    ]
                )
                st.dataframe(summary_df, use_container_width=True, hide_index=True)
    else:
        st.info("Sube uno o varios archivos Excel para comenzar.")


if __name__ == "__main__":
    main()
