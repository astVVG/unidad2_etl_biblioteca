# Mini ETL Biblioteca - Unidad 2

## Objetivo del proyecto

Desarrollar un mini proyecto ETL usando un dataset CSV de prestamos de biblioteca.

El flujo implementado es:

CSV -> limpieza basica -> validacion -> ETL -> mini Data Warehouse -> consultas -> evidencias

El proyecto permite leer un dataset, limpiar datos, validar errores controlados, cargar registros validos en MySQL, registrar registros rechazados y generar evidencias de ejecucion.

## Estructura del repositorio

```
unidad2_etl_biblioteca/
|-- data/
|   |-- prestamos_biblioteca_100.csv
|-- scripts/
|   |-- etl_biblioteca.py
|-- sql/
|   |-- consultas_verificacion.sql
|-- evidencias/
|   |-- evidencias_unidad2.pdf
|   |-- reporte_ejecucion.txt
|-- README.md
```

## Requisitos para ejecutarlo

Para ejecutar el proyecto se necesita:

* Python 3
* MySQL Server
* Base de datos biblioteca_dw
* Librerias de Python:

  * pandas
  * mysql-connector-python

## Crear la base de datos

Antes de ejecutar el script, se debe crear la base de datos en MySQL.

Ejecutar esta instruccion en MySQL:

```
CREATE DATABASE IF NOT EXISTS biblioteca_dw
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

## Instalar librerias

Desde la raiz del proyecto, ejecutar:

```
pip install pandas mysql-connector-python
```

## Configurar conexion a MySQL

En el archivo:

```
scripts/etl_biblioteca.py
```

Se deben editar los datos de conexion a MySQL:

```
DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", "TU_PASSWORD_DE_MYSQL"),
    "database": os.getenv("MYSQL_DATABASE", "biblioteca_dw"),
}
```

Se debe cambiar TU_PASSWORD_DE_MYSQL por la contraseña local de MySQL.

Tambien se debe cambiar el nombre del alumno en esta linea:

```
NOMBRE_ALUMNO = "TU NOMBRE COMPLETO"
```

## Ejecutar el script

Desde la raiz del proyecto, ejecutar:

```
python scripts/etl_biblioteca.py
```

## Resultado esperado

Al ejecutar el ETL, el resultado esperado es:

```
Filas leidas: 100
Filas cargadas: 98
Filas rechazadas: 2
Estado: FINALIZADO_CON_ERRORES
```

## Errores esperados

Los errores esperados son:

1. id_prestamo 5099: total_multa incorrecto.
2. id_prestamo 5002: id_prestamo duplicado.

## Tablas generadas

El script crea las siguientes tablas en MySQL:

* dim_alumno
* dim_carrera
* dim_libro
* dim_sede
* dim_fecha
* fact_prestamos
* etl_errores
* etl_log

## Consultas de verificacion

Las consultas se encuentran en:

```
sql/consultas_verificacion.sql
```

Estas consultas permiten verificar:

* Total de registros cargados.
* Total de errores registrados.
* Errores detectados.
* Ultimo estado del ETL.
* Total de multas por carrera.
* Total de multas por categoria.
* Promedio de dias de prestamo por sede.
* Top 5 libros con mayor total de multa.
* Prestamos detallados.
* Conteo de prestamos por sede.

## Evidencias

El script genera automaticamente el archivo:

```
evidencias/reporte_ejecucion.txt
```

El documento PDF de evidencias debe guardarse manualmente como:

```
evidencias/evidencias_unidad2.pdf
```

## Resultado final obligatorio

El proyecto debe cumplir con:

* 100 filas leidas.
* 98 filas cargadas en fact_prestamos.
* 2 filas rechazadas en etl_errores.
* Registro de ejecucion en etl_log.
* Archivo reporte_ejecucion.txt generado automaticamente.
* Archivo evidencias_unidad2.pdf agregado en la carpeta evidencias.