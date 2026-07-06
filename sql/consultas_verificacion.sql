USE biblioteca_dw;

-- 1. Cuantos registros hay en fact_prestamos
SELECT COUNT(*) AS total_registros_fact_prestamos
FROM fact_prestamos;

-- 2. Cuantos registros hay en etl_errores
SELECT COUNT(*) AS total_registros_etl_errores
FROM etl_errores;

-- 3. Que errores fueron registrados
SELECT
    id_error,
    fecha_error,
    archivo_origen,
    fila_csv,
    id_registro,
    descripcion_error,
    datos_originales
FROM etl_errores
ORDER BY id_error;

-- 4. Cual fue el ultimo estado registrado en etl_log
SELECT
    id_log,
    fecha_ejecucion,
    archivo_origen,
    filas_leidas,
    filas_cargadas,
    filas_rechazadas,
    estado
FROM etl_log
ORDER BY id_log DESC
LIMIT 1;

-- 5. Total de multas por carrera
SELECT
    dc.carrera,
    COUNT(fp.id_prestamo) AS total_prestamos,
    SUM(fp.total_multa) AS total_multas
FROM fact_prestamos fp
INNER JOIN dim_carrera dc ON fp.id_carrera = dc.id_carrera
GROUP BY dc.carrera
ORDER BY total_multas DESC;

-- 6. Total de multas por categoria de libro
SELECT
    dl.categoria,
    COUNT(fp.id_prestamo) AS total_prestamos,
    SUM(fp.total_multa) AS total_multas
FROM fact_prestamos fp
INNER JOIN dim_libro dl ON fp.id_libro = dl.id_libro
GROUP BY dl.categoria
ORDER BY total_multas DESC;

-- 7. Promedio de dias de prestamo por sede
SELECT
    ds.sede,
    AVG(fp.dias_prestamo) AS promedio_dias_prestamo
FROM fact_prestamos fp
INNER JOIN dim_sede ds ON fp.id_sede = ds.id_sede
GROUP BY ds.sede
ORDER BY promedio_dias_prestamo DESC;

-- 8. Los 5 libros con mayor total de multa
SELECT
    dl.libro,
    dl.categoria,
    COUNT(fp.id_prestamo) AS total_prestamos,
    SUM(fp.total_multa) AS total_multas
FROM fact_prestamos fp
INNER JOIN dim_libro dl ON fp.id_libro = dl.id_libro
GROUP BY dl.libro, dl.categoria
ORDER BY total_multas DESC
LIMIT 5;

-- 9. Prestamos detallados con fecha, alumno, carrera, libro, categoria, sede y total de multa
SELECT
    fp.id_prestamo,
    df.fecha,
    da.alumno,
    dc.carrera,
    dl.libro,
    dl.categoria,
    ds.sede,
    fp.dias_prestamo,
    fp.multa_diaria,
    fp.total_multa
FROM fact_prestamos fp
INNER JOIN dim_fecha df ON fp.id_fecha = df.id_fecha
INNER JOIN dim_alumno da ON fp.id_alumno = da.id_alumno
INNER JOIN dim_carrera dc ON fp.id_carrera = dc.id_carrera
INNER JOIN dim_libro dl ON fp.id_libro = dl.id_libro
INNER JOIN dim_sede ds ON fp.id_sede = ds.id_sede
ORDER BY fp.id_prestamo;

-- 10. Conteo de prestamos por sede
SELECT
    ds.sede,
    COUNT(fp.id_prestamo) AS total_prestamos
FROM fact_prestamos fp
INNER JOIN dim_sede ds ON fp.id_sede = ds.id_sede
GROUP BY ds.sede
ORDER BY total_prestamos DESC;