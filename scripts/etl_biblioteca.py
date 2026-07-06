from pathlib import Path
from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
import os

import pandas as pd
import mysql.connector


# ==========================================================
# CONFIGURACION DEL ALUMNO
# ==========================================================
NOMBRE_ALUMNO = "Ventura Gil Astrid Valeria"

# Puedes editar estos valores o usar variables de entorno:
# MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", "root"),
    "database": os.getenv("MYSQL_DATABASE", "biblioteca_dw"),
}


ROOT_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT_DIR / "data" / "prestamos_biblioteca_100.csv"
REPORTE_PATH = ROOT_DIR / "evidencias" / "reporte_ejecucion.txt"

COLUMNAS_ESPERADAS = [
    "id_prestamo",
    "fecha_prestamo",
    "alumno",
    "carrera",
    "libro",
    "categoria",
    "dias_prestamo",
    "multa_diaria",
    "sede",
    "total_multa",
]

COLUMNAS_TEXTO = ["alumno", "carrera", "libro", "categoria", "sede"]
COLUMNAS_NUMERICAS = ["id_prestamo", "dias_prestamo", "multa_diaria", "total_multa"]


def estandarizar_columnas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
        .str.replace("-", "_", regex=False)
    )
    return df


def limpiar_dataset(ruta_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta_csv, encoding="utf-8-sig")
    df = estandarizar_columnas(df)

    columnas_faltantes = [col for col in COLUMNAS_ESPERADAS if col not in df.columns]
    if columnas_faltantes:
        raise ValueError(f"Faltan columnas obligatorias: {columnas_faltantes}")

    df["_fila_csv"] = df.index + 2

    for col in COLUMNAS_TEXTO:
        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

    df["fecha_prestamo"] = pd.to_datetime(df["fecha_prestamo"], errors="coerce").dt.date

    for col in COLUMNAS_NUMERICAS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def es_nulo(valor) -> bool:
    if pd.isna(valor):
        return True
    if isinstance(valor, str) and valor.strip() == "":
        return True
    return False


def a_decimal(valor) -> Decimal:
    try:
        return Decimal(str(valor)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValueError(f"No se pudo convertir a decimal: {valor}")


def normalizar_para_json(valor):
    if pd.isna(valor):
        return None
    if hasattr(valor, "item"):
        return valor.item()
    return valor


def registrar_error(errores, fila, descripcion):
    datos_originales = {
        col: normalizar_para_json(fila[col])
        for col in COLUMNAS_ESPERADAS
        if col in fila.index
    }

    errores.append({
        "fecha_error": datetime.now(),
        "archivo_origen": CSV_PATH.name,
        "fila_csv": int(fila["_fila_csv"]),
        "id_registro": (
            "SIN_ID"
            if es_nulo(fila["id_prestamo"])
            else str(int(fila["id_prestamo"]))
        ),
        "descripcion_error": descripcion,
        "datos_originales": json.dumps(datos_originales, ensure_ascii=False, default=str),
    })


def validar_dataset(df: pd.DataFrame):
    registros_validos = []
    errores = []
    ids_vistos = set()

    for _, fila in df.iterrows():
        errores_obligatorios = []

        for col in COLUMNAS_ESPERADAS:
            if es_nulo(fila[col]):
                errores_obligatorios.append(f"{col} nulo o invalido")

        if errores_obligatorios:
            registrar_error(errores, fila, "; ".join(errores_obligatorios))
            continue

        id_prestamo = int(fila["id_prestamo"])

        if id_prestamo in ids_vistos:
            registrar_error(errores, fila, "id_prestamo duplicado")
            continue

        ids_vistos.add(id_prestamo)

        dias_prestamo = int(fila["dias_prestamo"])
        multa_diaria = a_decimal(fila["multa_diaria"])
        total_multa = a_decimal(fila["total_multa"])
        total_esperado = (Decimal(dias_prestamo) * multa_diaria).quantize(Decimal("0.01"))

        if total_multa != total_esperado:
            registrar_error(
                errores,
                fila,
                f"total_multa incorrecto. Esperado: {total_esperado}, recibido: {total_multa}",
            )
            continue

        registros_validos.append({
            "id_prestamo": id_prestamo,
            "fecha_prestamo": fila["fecha_prestamo"],
            "alumno": str(fila["alumno"]).strip(),
            "carrera": str(fila["carrera"]).strip(),
            "libro": str(fila["libro"]).strip(),
            "categoria": str(fila["categoria"]).strip(),
            "dias_prestamo": dias_prestamo,
            "multa_diaria": multa_diaria,
            "sede": str(fila["sede"]).strip(),
            "total_multa": total_multa,
        })

    return registros_validos, errores


def crear_base_de_datos():
    config = DB_CONFIG.copy()
    database = config.pop("database")

    conexion = mysql.connector.connect(**config)
    cursor = conexion.cursor()
    cursor.execute(
        f"CREATE DATABASE IF NOT EXISTS `{database}` "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    conexion.commit()
    cursor.close()
    conexion.close()


def obtener_conexion():
    return mysql.connector.connect(**DB_CONFIG)


def crear_tablas(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dim_alumno (
            id_alumno INT AUTO_INCREMENT PRIMARY KEY,
            alumno VARCHAR(150) NOT NULL,
            UNIQUE KEY uk_dim_alumno_alumno (alumno)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dim_carrera (
            id_carrera INT AUTO_INCREMENT PRIMARY KEY,
            carrera VARCHAR(100) NOT NULL,
            UNIQUE KEY uk_dim_carrera_carrera (carrera)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dim_libro (
            id_libro INT AUTO_INCREMENT PRIMARY KEY,
            libro VARCHAR(200) NOT NULL,
            categoria VARCHAR(100) NOT NULL,
            UNIQUE KEY uk_dim_libro_libro_categoria (libro, categoria)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dim_sede (
            id_sede INT AUTO_INCREMENT PRIMARY KEY,
            sede VARCHAR(100) NOT NULL,
            UNIQUE KEY uk_dim_sede_sede (sede)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dim_fecha (
            id_fecha INT AUTO_INCREMENT PRIMARY KEY,
            fecha DATE NOT NULL,
            anio INT NOT NULL,
            mes INT NOT NULL,
            dia INT NOT NULL,
            UNIQUE KEY uk_dim_fecha_fecha (fecha)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fact_prestamos (
            id_prestamo INT PRIMARY KEY,
            id_fecha INT NOT NULL,
            id_alumno INT NOT NULL,
            id_carrera INT NOT NULL,
            id_libro INT NOT NULL,
            id_sede INT NOT NULL,
            dias_prestamo INT NOT NULL,
            multa_diaria DECIMAL(10,2) NOT NULL,
            total_multa DECIMAL(10,2) NOT NULL,
            CONSTRAINT fk_fact_fecha
                FOREIGN KEY (id_fecha) REFERENCES dim_fecha(id_fecha),
            CONSTRAINT fk_fact_alumno
                FOREIGN KEY (id_alumno) REFERENCES dim_alumno(id_alumno),
            CONSTRAINT fk_fact_carrera
                FOREIGN KEY (id_carrera) REFERENCES dim_carrera(id_carrera),
            CONSTRAINT fk_fact_libro
                FOREIGN KEY (id_libro) REFERENCES dim_libro(id_libro),
            CONSTRAINT fk_fact_sede
                FOREIGN KEY (id_sede) REFERENCES dim_sede(id_sede)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS etl_errores (
            id_error INT AUTO_INCREMENT PRIMARY KEY,
            fecha_error DATETIME NOT NULL,
            archivo_origen VARCHAR(255) NOT NULL,
            fila_csv INT NOT NULL,
            id_registro VARCHAR(50),
            descripcion_error TEXT NOT NULL,
            datos_originales LONGTEXT NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS etl_log (
            id_log INT AUTO_INCREMENT PRIMARY KEY,
            fecha_ejecucion DATETIME NOT NULL,
            archivo_origen VARCHAR(255) NOT NULL,
            filas_leidas INT NOT NULL,
            filas_cargadas INT NOT NULL,
            filas_rechazadas INT NOT NULL,
            estado VARCHAR(50) NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)


def limpiar_tablas(cursor):
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
    cursor.execute("TRUNCATE TABLE fact_prestamos;")
    cursor.execute("TRUNCATE TABLE dim_alumno;")
    cursor.execute("TRUNCATE TABLE dim_carrera;")
    cursor.execute("TRUNCATE TABLE dim_libro;")
    cursor.execute("TRUNCATE TABLE dim_sede;")
    cursor.execute("TRUNCATE TABLE dim_fecha;")
    cursor.execute("TRUNCATE TABLE etl_errores;")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")


def obtener_o_crear_id(cursor, tabla, id_columna, columnas, valores):
    where = " AND ".join([f"{col} = %s" for col in columnas])
    cursor.execute(
        f"SELECT {id_columna} FROM {tabla} WHERE {where}",
        tuple(valores),
    )
    resultado = cursor.fetchone()

    if resultado:
        return resultado[0]

    columnas_sql = ", ".join(columnas)
    placeholders = ", ".join(["%s"] * len(columnas))
    cursor.execute(
        f"INSERT INTO {tabla} ({columnas_sql}) VALUES ({placeholders})",
        tuple(valores),
    )
    return cursor.lastrowid


def cargar_errores(cursor, errores):
    sql = """
        INSERT INTO etl_errores (
            fecha_error,
            archivo_origen,
            fila_csv,
            id_registro,
            descripcion_error,
            datos_originales
        )
        VALUES (%s, %s, %s, %s, %s, %s);
    """

    for error in errores:
        cursor.execute(sql, (
            error["fecha_error"],
            error["archivo_origen"],
            error["fila_csv"],
            error["id_registro"],
            error["descripcion_error"],
            error["datos_originales"],
        ))


def cargar_registros_validos(cursor, registros_validos):
    sql_fact = """
        INSERT INTO fact_prestamos (
            id_prestamo,
            id_fecha,
            id_alumno,
            id_carrera,
            id_libro,
            id_sede,
            dias_prestamo,
            multa_diaria,
            total_multa
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
    """

    for r in registros_validos:
        fecha = r["fecha_prestamo"]

        id_fecha = obtener_o_crear_id(
            cursor,
            "dim_fecha",
            "id_fecha",
            ["fecha", "anio", "mes", "dia"],
            [fecha, fecha.year, fecha.month, fecha.day],
        )

        id_alumno = obtener_o_crear_id(
            cursor,
            "dim_alumno",
            "id_alumno",
            ["alumno"],
            [r["alumno"]],
        )

        id_carrera = obtener_o_crear_id(
            cursor,
            "dim_carrera",
            "id_carrera",
            ["carrera"],
            [r["carrera"]],
        )

        id_libro = obtener_o_crear_id(
            cursor,
            "dim_libro",
            "id_libro",
            ["libro", "categoria"],
            [r["libro"], r["categoria"]],
        )

        id_sede = obtener_o_crear_id(
            cursor,
            "dim_sede",
            "id_sede",
            ["sede"],
            [r["sede"]],
        )

        cursor.execute(sql_fact, (
            r["id_prestamo"],
            id_fecha,
            id_alumno,
            id_carrera,
            id_libro,
            id_sede,
            r["dias_prestamo"],
            r["multa_diaria"],
            r["total_multa"],
        ))


def registrar_log(cursor, filas_leidas, filas_cargadas, filas_rechazadas, estado):
    cursor.execute("""
        INSERT INTO etl_log (
            fecha_ejecucion,
            archivo_origen,
            filas_leidas,
            filas_cargadas,
            filas_rechazadas,
            estado
        )
        VALUES (%s, %s, %s, %s, %s, %s);
    """, (
        datetime.now(),
        CSV_PATH.name,
        filas_leidas,
        filas_cargadas,
        filas_rechazadas,
        estado,
    ))


def generar_reporte_txt(filas_leidas, filas_cargadas, filas_rechazadas, estado, errores):
    REPORTE_PATH.parent.mkdir(parents=True, exist_ok=True)

    lineas = [
        "REPORTE DE EJECUCION ETL - BIBLIOTECA",
        "=" * 45,
        f"Nombre del alumno: {NOMBRE_ALUMNO}",
        f"Fecha y hora de ejecucion: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Archivo procesado: {CSV_PATH.as_posix()}",
        f"Filas leidas: {filas_leidas}",
        f"Filas cargadas: {filas_cargadas}",
        f"Filas rechazadas: {filas_rechazadas}",
        f"Estado final: {estado}",
        "",
        "Errores detectados:",
    ]

    if errores:
        for error in errores:
            lineas.append(
                f"- Fila CSV {error['fila_csv']} | "
                f"id_registro {error['id_registro']} | "
                f"{error['descripcion_error']}"
            )
    else:
        lineas.append("- Sin errores detectados.")

    REPORTE_PATH.write_text("\n".join(lineas), encoding="utf-8")


def main():
    filas_leidas = 0
    filas_cargadas = 0
    filas_rechazadas = 0
    estado = "ERROR_GENERAL"
    errores = []

    try:
        print("Leyendo dataset CSV...")
        df = limpiar_dataset(CSV_PATH)
        filas_leidas = len(df)

        print("Validando registros...")
        registros_validos, errores = validar_dataset(df)
        filas_cargadas = len(registros_validos)
        filas_rechazadas = len(errores)
        estado = "FINALIZADO" if filas_rechazadas == 0 else "FINALIZADO_CON_ERRORES"

        print("Conectando a MySQL...")
        crear_base_de_datos()
        conexion = obtener_conexion()
        cursor = conexion.cursor()

        print("Creando tablas si no existen...")
        crear_tablas(cursor)

        print("Limpiando tablas antes de cargar...")
        limpiar_tablas(cursor)

        print("Cargando registros validos...")
        cargar_registros_validos(cursor, registros_validos)

        print("Registrando errores...")
        cargar_errores(cursor, errores)

        print("Registrando bitacora ETL...")
        registrar_log(cursor, filas_leidas, filas_cargadas, filas_rechazadas, estado)

        conexion.commit()

        cursor.close()
        conexion.close()

    except Exception as e:
        estado = "ERROR_GENERAL"
        print(f"Error general del ETL: {e}")

    finally:
        generar_reporte_txt(filas_leidas, filas_cargadas, filas_rechazadas, estado, errores)

        print("\nResultado de ejecucion")
        print("-" * 30)
        print(f"Filas leidas: {filas_leidas}")
        print(f"Filas cargadas: {filas_cargadas}")
        print(f"Filas rechazadas: {filas_rechazadas}")
        print(f"Estado: {estado}")
        print(f"Reporte generado: {REPORTE_PATH}")


if __name__ == "__main__":
    main()