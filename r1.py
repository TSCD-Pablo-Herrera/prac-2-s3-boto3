import sys
from datetime import datetime, timezone

import boto3


def _opt_extract():
    parametros = sys.argv[1:]
    configuracion = {"cubeta": None, "ruta_raiz": ""}
    indice = 0
    while indice < len(parametros):
        if parametros[indice] == "--bucket" and indice + 1 < len(parametros):
            configuracion["cubeta"] = parametros[indice + 1]
        elif parametros[indice] == "--prefix" and indice + 1 < len(parametros):
            configuracion["ruta_raiz"] = parametros[indice + 1]
        indice += 1

    if not configuracion["cubeta"]:
        raise ValueError("Falta el argumento obligatorio: --bucket")

    return configuracion


def process_and_upload():
    cfg = _opt_extract()
    conexion_s3 = boto3.client("s3")
    prefijo_base = f"{cfg['ruta_raiz'].strip('/')}/" if cfg['ruta_raiz'] else ""
    ahora = datetime.now(timezone.utc)

    anho_str = ahora.strftime("%Y")
    mes_str = ahora.strftime("%m")
    dia_str = ahora.strftime("%d")

    particion_tiempo = f"year={anho_str}/month={mes_str}/day={dia_str}"
    tipo_fuente = "sensores"

    entradas_crudas = ["1,1727733600,val:42", "2,1727733600,val:99"]
    texto_raw = "id,timestamp,raw_payload\n" + "\n".join(entradas_crudas) + "\n"

    lineas_limpias = []
    valores_numericos = []

    for reg in entradas_crudas:
        i_id, i_ts, i_val_str = reg.split(",")
        num_val = float(i_val_str.split(":")[1])
        iso_tiempo = datetime.fromtimestamp(int(i_ts), timezone.utc).isoformat()
        lineas_limpias.append(f"{i_id},{iso_tiempo},{num_val}")
        valores_numericos.append(num_val)

    texto_trusted = "id,timestamp,sensor_value\n" + "\n".join(lineas_limpias) + "\n"

    media_val = sum(valores_numericos) / len(valores_numericos) if valores_numericos else 0.0
    texto_analytics = (
        "year,month,day,avg_sensor_value,total_readings\n"
        f"{anho_str},{mes_str},{dia_str},{media_val:.2f},{len(valores_numericos)}\n"
    )

    rutas_s3 = {
        "raw": f"{prefijo_base}raw/{tipo_fuente}/{particion_tiempo}/datos_crudos.csv",
        "trusted": f"{prefijo_base}trusted/{tipo_fuente}/{particion_tiempo}/datos_limpios.csv",
        "analytics": f"{prefijo_base}analytics/{tipo_fuente}/{particion_tiempo}/kpis_agregados.csv",
    }

    cuerpos_datos = {
        "raw": texto_raw,
        "trusted": texto_trusted,
        "analytics": texto_analytics
    }

    metadatos_mapa = {
        "raw": {"layer": "raw", "data-type": tipo_fuente, "rows": str(len(entradas_crudas)), "derived-from": "none"},
        "trusted": {"layer": "trusted", "data-type": tipo_fuente, "rows": str(len(lineas_limpias)), "derived-from": "raw"},
        "analytics": {"layer": "analytics", "data-type": tipo_fuente, "rows": "1", "derived-from": "trusted"}
    }

    print("\n=== [PROCESO] SUBIDA DE CAPAS AL BUCKET ===")
    for capa_id, objeto_ruta in rutas_s3.items():
        conexion_s3.put_object(
            Bucket=cfg["cubeta"],
            Key=objeto_ruta,
            Body=cuerpos_datos[capa_id].encode("utf-8"),
            ContentType="text/csv",
            Metadata=metadatos_mapa[capa_id]
        )
        print(f"-> Guardado [{capa_id.upper()}]: s3://{cfg['cubeta']}/{objeto_ruta}")

    print("\n=== [INVENTARIO Y METADATOS] ===")
    print(f"{'CAPA':<10} {'FILAS':>5} {'ORIGEN':<12} RUTA COMPLETA")
    print("-" * 65)

    for capa_id in rutas_s3.keys():
        respuesta = conexion_s3.list_objects_v2(
            Bucket=cfg["cubeta"],
            Prefix=f"{prefijo_base}{capa_id}/"
        )
        for elemento in respuesta.get("Contents", []):
            detalles_objeto = conexion_s3.head_object(Bucket=cfg["cubeta"], Key=elemento["Key"])
            m = detalles_objeto["Metadata"]
            print(f"{m['layer']:<10} {m['rows']:>5} {m['derived-from']:<12} {elemento['Key']}")


if __name__ == "__main__":
    process_and_upload()
