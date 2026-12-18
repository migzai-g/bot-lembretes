import re
import threading
import time
from datetime import datetime, timedelta

lembretes = []  
trava = threading.Lock()  

PADRAO_HORA = re.compile(
    r"me lembra de (.+?) (?:às|as) (\d{1,2})(?:[:h](\d{2}))?h?$",
    re.IGNORECASE,
)

PADRAO_EM = re.compile(
    r"me lembra de (.+?) em (\d+) (segundos?|minutos?|horas?)$",
    re.IGNORECASE,
)


def interpretar(frase):
    """Transforma a frase em (texto, datetime). Retorna None se não entender."""
    frase = frase.strip()
    agora = datetime.now()

    m = PADRAO_HORA.match(frase)
    if m:
        texto = m.group(1)
        hora = int(m.group(2))
        minuto = int(m.group(3) or 0)
        if hora > 23 or minuto > 59:
            return None
        quando = agora.replace(hour=hora, minute=minuto, second=0, microsecond=0)
        if quando <= agora:  # se já passou hoje, vira amanhã
            quando += timedelta(days=1)
        return texto, quando

    m = PADRAO_EM.match(frase)
    if m:
        texto = m.group(1)
        quantidade = int(m.group(2))
        unidade = m.group(3).lower()
        if unidade.startswith("segundo"):
            delta = timedelta(seconds=quantidade)
        elif unidade.startswith("minuto"):
            delta = timedelta(minutes=quantidade)
        else:
            delta = timedelta(hours=quantidade)
        return texto, agora + delta

    return None


def vigiar():
    """Roda em segundo plano: a cada segundo vê se algum lembrete venceu."""
    while True:
        agora = datetime.now()
        with trava:
            vencidos = [l for l in lembretes if l["quando"] <= agora]
            for l in vencidos:
                lembretes.remove(l)
        for l in vencidos:
            print(f"\n\a🔔 LEMBRETE: {l['texto']}")
            print("> ", end="", flush=True)
        time.sleep(1)


def listar():
    with trava:
        if not lembretes:
            print("Nenhum lembrete ativo.")
            return
        for i, l in enumerate(sorted(lembretes, key=lambda x: x["quando"]), 1):
            print(f"{i}. {l['quando']:%d/%m %H:%M} - {l['texto']}")


def main():
    print("Bot de lembretes. Exemplos:")
    print("  me lembra de tomar agua às 18h")
    print("  me lembra de ligar pro joao em 10 minutos")
    print("Comandos: lista | sair\n")

    threading.Thread(target=vigiar, daemon=True).start()

    while True:
        entrada = input("> ").strip()
        if not entrada:
            continue
        if entrada.lower() == "sair":
            break
        if entrada.lower() == "lista":
            listar()
            continue

        resultado = interpretar(entrada)
        if resultado is None:
            print("Não entendi. Tenta: 'me lembra de X às 18h' ou 'em 10 minutos'.")
            continue

        texto, quando = resultado
        with trava:
            lembretes.append({"texto": texto, "quando": quando})
        print(f"Ok! Aviso você em {quando:%d/%m às %H:%M}.")


if __name__ == "__main__":
    main()