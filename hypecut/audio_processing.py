import subprocess


class AudioProcessingError(Exception):
    pass


def build_ducked_audio(
    input_path: str,
    output_path: str,
    duck_start_sec: float,
    duck_end_sec: float,
    low_volume: float = 0.25,
    transition_sec: float = 0.4,
) -> None:
    """Gera uma cópia do áudio de entrada com um "duck" (baixada de volume)
    entre duck_start_sec e duck_end_sec, com uma rampa suave de
    transition_sec na entrada e na saída do trecho baixo.

    Existe porque a API de scripting do DaVinci Resolve NÃO suporta
    automação/fade/mixer de áudio (Fairlight fica de fora do script) — o
    volume variável no tempo precisa ser resolvido fora do Resolve, num
    arquivo já pronto, que depois é só posicionado como um clipe comum.

    A curva é construída com a expressão de volume do próprio ffmpeg
    (eval=frame), sem precisar de nenhuma lib de áudio adicional.
    """
    if duck_end_sec <= duck_start_sec:
        raise ValueError("duck_end_sec precisa ser maior que duck_start_sec.")
    if not (0.0 <= low_volume <= 1.0):
        raise ValueError("low_volume precisa estar entre 0.0 e 1.0.")

    ramp_up_end = duck_start_sec + transition_sec
    ramp_down_start = duck_end_sec - transition_sec
    if ramp_down_start < ramp_up_end:
        # Trecho de duck curto demais para caber as duas rampas — encurta
        # cada rampa pela metade do trecho disponível em vez de falhar.
        mid = (duck_start_sec + duck_end_sec) / 2
        ramp_up_end = mid
        ramp_down_start = mid

    volume_expr = (
        f"if(lt(t,{duck_start_sec}),1,"
        f"if(lt(t,{ramp_up_end}),1-(1-{low_volume})*(t-{duck_start_sec})/{transition_sec},"
        f"if(lt(t,{ramp_down_start}),{low_volume},"
        f"if(lt(t,{duck_end_sec}),{low_volume}+(1-{low_volume})*(t-{ramp_down_start})/{transition_sec},"
        f"1))))"
    )

    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-af", f"volume=eval=frame:volume='{volume_expr}'",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise AudioProcessingError(f"ffmpeg falhou ao gerar o duck de áudio: {result.stderr}")
