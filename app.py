from decimal import Decimal, ROUND_HALF_UP
from flask import Flask, render_template, request

app = Flask(__name__)

ASIGNATURAS = [
    {"id": "matematicas", "nombre": "Matemáticas"},
    {"id": "lectura", "nombre": "Lectura crítica"},
    {"id": "sociales", "nombre": "Sociales y ciudadanas"},
    {"id": "ciencias", "nombre": "Ciencias naturales"},
    {"id": "ingles", "nombre": "Inglés"},
]

NIVELES_CALCULO = {
    "intermedio": {
        "nombre": "Nivel Intermedio (Aprueba desde 56 pts)",
        "exponente": 0.82,
        "rangos": {
            "bajo": "0 a 55 pts",
            "basico": "56 a 69 pts",
            "alto": "70 a 92 pts",
            "superior": "93 a 100 pts",
        },
    },
    "exigente": {
        "nombre": "Nivel Exigente (Aprueba desde 62 pts)",
        "exponente": 1.00,
        "rangos": {
            "bajo": "0 a 61 pts",
            "basico": "62 a 73 pts",
            "alto": "74 a 93 pts",
            "superior": "94 a 100 pts",
        },
    },
}


def redondear_un_decimal(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def calcular_nota(puntaje: Decimal, exponente: float) -> Decimal:
    proporcion = float(puntaje) / 100.0
    nota_exacta = Decimal(str(1.0 + 4.0 * (proporcion ** exponente)))
    return redondear_un_decimal(nota_exacta)


def clasificar_desempeno(nota: Decimal) -> dict:
    if nota < Decimal("3.5"):
        return {
            "nivel": "DESEMPEÑO BAJO",
            "clase": "bajo",
            "estado": "Reprobó",
        }
    if nota < Decimal("4.0"):
        return {
            "nivel": "DESEMPEÑO BÁSICO",
            "clase": "basico",
            "estado": "Aprobó",
        }
    if nota < Decimal("4.8"):
        return {
            "nivel": "DESEMPEÑO ALTO",
            "clase": "alto",
            "estado": "Aprobó",
        }
    return {
        "nivel": "DESEMPEÑO SUPERIOR",
        "clase": "superior",
        "estado": "Aprobó",
    }


@app.route("/", methods=["GET", "POST"])
def index():
    resultados = None
    resumen = None
    error = None
    valores_ingresados = {}
    nivel_seleccionado = request.form.get("nivel", "intermedio")

    if nivel_seleccionado not in NIVELES_CALCULO:
        nivel_seleccionado = "intermedio"

    config_nivel = NIVELES_CALCULO[nivel_seleccionado]

    if request.method == "POST":
        try:
            puntajes_numericos = {}
            lista_resultados = []
            suma_notas = Decimal("0.0")

            for asig in ASIGNATURAS:
                campo = asig["id"]
                raw = request.form.get(campo, "").strip().replace(",", ".")
                valores_ingresados[campo] = raw

                if not raw:
                    raise ValueError(f"Falta ingresar el puntaje de {asig['nombre']}.")

                puntaje = Decimal(raw)
                if puntaje < Decimal("0") or puntaje > Decimal("100"):
                    raise ValueError(
                        f"El puntaje de {asig['nombre']} debe estar entre 0 y 100."
                    )

                nota = calcular_nota(puntaje, config_nivel["exponente"])
                clasificacion = clasificar_desempeno(nota)

                puntajes_numericos[campo] = puntaje
                suma_notas += nota

                lista_resultados.append(
                    {
                        "asignatura": asig["nombre"],
                        "puntaje": int(puntaje) if puntaje == int(puntaje) else float(puntaje),
                        "nota": f"{nota:.1f}",
                        "nivel": clasificacion["nivel"],
                        "clase": clasificacion["clase"],
                        "estado": clasificacion["estado"],
                    }
                )

            promedio = redondear_un_decimal(suma_notas / Decimal("5"))
            clasificacion_general = clasificar_desempeno(promedio)

            global_ponderado = (
                Decimal("3")
                * (
                    puntajes_numericos["matematicas"]
                    + puntajes_numericos["lectura"]
                    + puntajes_numericos["sociales"]
                    + puntajes_numericos["ciencias"]
                )
                + puntajes_numericos["ingles"]
            ) / Decimal("13") * Decimal("5")
            puntaje_global = int(
                global_ponderado.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            )

            resultados = lista_resultados
            resumen = {
                "promedio": f"{promedio:.1f}",
                "nivel": clasificacion_general["nivel"],
                "clase": clasificacion_general["clase"],
                "estado": clasificacion_general["estado"].upper(),
                "puntaje_global": puntaje_global,
                "nombre_nivel": config_nivel["nombre"],
            }

        except ValueError as exc:
            error = str(exc)
        except Exception:
            error = "Verifica que todos los puntajes sean números válidos entre 0 y 100."

    return render_template(
        "index.html",
        asignaturas=ASIGNATURAS,
        niveles=NIVELES_CALCULO,
        nivel_seleccionado=nivel_seleccionado,
        rangos_activos=config_nivel["rangos"],
        valores=valores_ingresados,
        resultados=resultados,
        resumen=resumen,
        error=error,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
