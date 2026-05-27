# Depurador de contactos Ecuador

Aplicacion web en Python + Streamlit para subir uno o varios archivos Excel (`.xls` o `.xlsx`), consolidar contactos, normalizar celulares ecuatorianos y exportar una base limpia.

## Resultado esperado

El archivo final contiene solo dos columnas:

- `NOMBRE Y APELLIDO`
- `NUMERO`

Los numeros validos se exportan exactamente en formato internacional:

```text
+5939XXXXXXXX
```

Ejemplo:

```text
0983582677 -> +593983582677
983582677  -> +593983582677
+593983582677 -> +593983582677
```

## Instalacion local

1. Crea y activa un entorno virtual:

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Instala dependencias:

```bash
pip install -r requirements.txt
```

3. Ejecuta la app:

```bash
streamlit run app.py
```

## Uso

1. Sube uno o varios archivos `.xls` o `.xlsx`.
2. Revisa si la app detecto correctamente las columnas de nombre y telefono.
3. Si alguna columna no se detecta con seguridad, seleccionala manualmente.
4. Presiona `Procesar archivos`.
5. Revisa el resumen, la vista previa final, depurados y duplicados.
6. Descarga:
   - Excel final limpio.
   - Reporte completo con hojas `SALIDA_FINAL`, `RESUMEN`, `DEPURADOS` y `DUPLICADOS`.

## Reglas principales

- Solo se aceptan celulares ecuatorianos que puedan convertirse a `+5939XXXXXXXX`.
- Se excluyen numeros fijos, incompletos, demasiado largos, con letras, correos, extranjeros o valores invalidos.
- Los nombres se limpian en mayusculas y sin espacios dobles.
- Los duplicados se detectan por numero normalizado.
- Si se activa la opcion de omitir duplicados, solo se conserva el primer registro por numero.

## Estructura

```text
.
|-- app.py
|-- requirements.txt
|-- README.md
|-- src/
|   `-- contact_cleaner/
|       |-- __init__.py
|       |-- column_detection.py
|       |-- export.py
|       |-- normalization.py
|       `-- processing.py
`-- tests/
    `-- test_normalization.py
```

## Despliegue

La app esta preparada para Streamlit Community Cloud u otro host compatible con Python. Incluye `requirements.txt`; en despliegue solo apunta el comando de arranque a:

```bash
streamlit run app.py
```
