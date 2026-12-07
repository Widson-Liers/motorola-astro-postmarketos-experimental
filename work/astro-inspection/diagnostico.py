"""Automação do diagnóstico temporário do Xorg no Motorola astro. Veja ESTADO.md."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
FILES = ROOT / "outputs/instalacao-astro"
TOOLS = ROOT / "work/android-platform-tools/platform-tools"
RUNS = FILES / "testes"
IMAGE = FILES / "astro-himax-early-record-ram.img"
KIT = FILES / "astro-stack.tar"
IMAGE_HASH = "a9d4a48ce1dad5460e55762567e8841f224b32c8efcc14256589a336fc56014a"
KIT_HASH = "b554d848500acb8f867c17f4a4f8c6cf65c55c3c46f783efeccc53243b1cfee9"
REPORTS = ("run-id.txt", "status.txt", "gdb.txt", "xorg.txt", "touch.txt", "window.txt", "kernel.txt", "kernel-early.txt", "input.txt", "raw-touch.txt", "maintenance.txt", "firmware.txt", "usb-reparo.txt", "kernel-live.txt", "network-live.txt", "hub.txt", "hub-state.json", "hub-validation.json", "hub-kernel.txt", "hub-ssh.txt", "hub-worker.txt", "buttons.txt", "video-local-mpv.txt", "video-local-launch.txt", "jellyfin-start.txt", "watchdog.txt", "kernel-final.txt", "audio-native.txt", "audio-firmware.txt", "audio-service.txt", "video-audio-mpv.txt", "video-audio-launch.txt", "wifi-driver.txt", "wifi-firmware.txt", "wifi-radio.txt", "wireless-state.json", "bluetooth.txt")
active = FILES / "active-image.json"
MAINTENANCE = False
if active.is_file():
    selected = json.loads(active.read_text(encoding="utf-8"))
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+\.img", selected["image"]):
        raise ValueError("Nome de imagem inválido no manifesto.")
    IMAGE = FILES / selected["image"]
    IMAGE_HASH = selected["sha256"]
    MAINTENANCE = selected.get("maintenance", False)


def check_files():
    for path, expected in ((IMAGE, IMAGE_HASH), (KIT, KIT_HASH)):
        with path.open("rb") as stream:
            digest = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != expected:
            raise ValueError(f"Assinatura inesperada: {path.name}")


def command(tool, *args, timeout=20):
    result = subprocess.run([str(TOOLS / (tool + ".exe")), *args], capture_output=True,
                            timeout=timeout)
    if result.returncode:
        error = (result.stderr or result.stdout).decode(errors="replace").strip()
        raise RuntimeError(f"{tool}: {error or result.returncode}")
    return (result.stdout + result.stderr).decode(errors="replace").strip()


def wait_for(callback, seconds):
    deadline = time.monotonic() + seconds
    while True:
        if callback():
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(3)


def adb(serial, *args):
    return command("adb", "-s", serial, *args)


def phone():
    serial = command("adb", "-d", "get-serialno")
    if (adb(serial, "shell", "getprop ro.boot.hardware.sku") != "XT2073-2"
            or adb(serial, "shell", "getprop ro.product.device") != "astro"):
        raise ValueError("Modelo inesperado.")
    return serial


def card_path(serial, run):
    path = adb(serial, "shell", 'for f in /storage/????-????/ASTRODIAG/request.txt; do '
               'if [ -r "$f" ]; then echo "$f"; fi; done')
    if not re.fullmatch(r"/storage/[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}/ASTRODIAG/request\.txt", path):
        raise ValueError("Cartão de diagnóstico ausente ou inacessível. Desbloqueie o Android.")
    if adb(serial, "shell", "cat " + path) != run.name:
        raise ValueError("O cartão pertence a outra execução.")
    return path.rsplit("/", 1)[0]


def legacy_summary(run):
    status = run / "status.txt"
    report = run / "gdb.txt"
    if not status.exists():
        return "Nenhum registro persistente coletado."
    lines = report.read_text(errors="replace").splitlines() if report.exists() else []
    signal = next((s.strip() for s in lines if "received signal SIGSEGV" in s), "")
    frames = [s.strip() for s in lines if re.match(r"^#[0-2]\s", s)]
    if signal and frames:
        return "\n".join([signal, *frames])
    xorg = run / "xorg.txt"
    if xorg.is_file():
        trace = [line for line in xorg.read_text(errors="replace").splitlines() if "astro-drm " in line]
        if trace:
            return "\n".join(trace[-6:])
    return "Sem pilha confirmada. Última etapa: " + status.read_text(errors="replace").strip()[-150:]


def summary(run):
    def read(name):
        path = run / name
        return path.read_text(errors="replace") if path.is_file() else ""
    status, touch, window = read("status.txt"), read("touch.txt"), read("window.txt")
    result = [f"Execução {run.name}", legacy_summary(run)]
    result.append("Xfce: " + ("processo ativo" if "Xfce panel running" in status else "não confirmado"))
    result.append("Entrada: " + ("controlador encontrado; abrir leitor não comprova eventos" if "Himax input:" in touch else "não confirmada"))
    result.append("Janela: " + ("mapeada pelo GTK; visibilidade física não comprovada" if "Janela exibida" in window else "não confirmada"))
    result.append("Clique: " + ("registrado pelo aplicativo" if "Teste de toque confirmado" in status else "não confirmado"))
    result.append("Kernel: " + ("coletado" if read("kernel.txt") else "ausente; não concluir sucesso do firmware"))
    raw = read("raw-touch.txt")
    total = re.search(r"TOTAL_EVENTS (\d+)", raw)
    result.append("Eventos brutos: " + (total.group(1) if total else "captura incompleta ou ausente"))
    firmware = read('firmware.txt')
    result.append('Firmware HLT: ' + ('entrega registrada' if 'Firmware delivered: hlt_Himax_firmware.bin' in firmware else 'entrega não confirmada'))
    usb = read('usb-reparo.txt').splitlines()
    failure = next((line for line in reversed(usb) if 'Falha na etapa' in line), '')
    error = next((line for line in reversed(usb) if 'write error:' in line or 'mkdir:' in line), '')
    metadata = json.loads(read('execucao.json') or '{}')
    if metadata.get('ssh_confirmado'):
        result.append('USB: SSH autenticado e coleta ao vivo confirmados')
    elif failure:
        result.append('USB: ' + failure[:200] + ('; ' + error[:160] if error else ''))
    else:
        result.append('USB: ' + ('DHCP/SSH iniciados; confirmar no PC' if any('DHCP e SSH iniciados' in line for line in usb) else 'sem confirmação de conexão'))
    rejected = read('kernel.txt').count('Wrong NDP SIGN')
    if rejected:
        result.append(f'NCM: {rejected} rejeições de assinatura NDP no kernel; rede ainda não validada')
    hub = json.loads(read('hub-validation.json') or '{}')
    if hub:
        addresses = ', '.join(item.get('ip', '?') for item in hub.get('ethernet', []))
        result.append('Hub Ethernet: ' + addresses + '; HTTPS ' + ('confirmado' if hub.get('internet', {}).get('success') else 'não confirmado'))
        for disk in hub.get('storage', []):
            result.append('Hub disco: ' + disk['device'] + '; somente leitura=' + str(disk.get('read_only')) + '; amostra=' + str(disk.get('sample_bytes_read', 0)) + ' bytes')
        battery = hub.get('power', {}).get('qcom_battery', {})
        result.append('Hub alimentação: ' + battery.get('status', '?') + '; bateria ' + battery.get('capacity', '?') + '%')
    return "\n".join(result)


def note(run, message):
    with (run / "pc.log").open("a", encoding="utf-8") as stream:
        stream.write(time.strftime("%Y-%m-%d %H:%M:%S ") + message + "\n")


def collect(run, serial=None, card=None):
    if card:
        src = card / run.name
        if (src / REPORTS[0]).read_text().strip() != run.name:
            raise ValueError("O registro do cartão pertence a outra execução.")
    else:
        src = card_path(serial, run) + "/" + run.name
        if adb(serial, "shell", f"if [ -f {src}/run-id.txt ]; then echo yes; fi") != "yes":
            message = "Cartão e ID conferidos, mas a execução não criou registro persistente. Falha anterior à criação do relatório; causa ainda indeterminada."
            (run / "coleta-ausente.txt").write_text(message + "\n", encoding="utf-8")
            note(run, message)
            return message
        if adb(serial, "shell", f"cat {src}/run-id.txt") != run.name:
            raise ValueError("Identificador do registro divergente.")
    for name in REPORTS:
        if card:
            if not (src / name).is_file():
                continue
            data = (src / name).read_bytes()
        else:
            # Ignore only files that the guest did not reach. Keep complete logs on disk.
            if adb(serial, "shell", f"if [ -f {src}/{name} ]; then echo yes; fi") != "yes":
                continue
            result = subprocess.run([str(TOOLS / "adb.exe"), "-s", serial, "exec-out",
                                     "cat", f"{src}/{name}"], capture_output=True,
                                    check=True, timeout=30)
            data = result.stdout
        tmp = run / (name + ".partial")
        tmp.write_bytes(data)
        tmp.replace(run / name)
    return summary(run)


def run_trial(run):
    check_files()
    serial = phone()
    src = card_path(serial, run)
    if adb(serial, "shell", f"sha256sum {src}/stack.tar").split()[0] != KIT_HASH:
        raise ValueError("Kit no cartão divergente.")
    if adb(serial, "shell", f"if [ -e {src}/{run.name} ]; then echo used; fi"):
        raise ValueError("Já existe registro deste teste no cartão.")
    boot_temporario(run, serial, IMAGE, IMAGE_HASH)
    if MAINTENANCE:
        note(run, "Imagem de manutenção enviada. Confirmar SSH separadamente; lease de cinco minutos após PID 1 Linux.")
        print("Boot aceito; acesso USB/SSH ainda precisa de confirmação. Use manutencao.py estado.")
        return
    aguardar_diagnostico(run, serial)


def boot_temporario(run, serial, image, expected_hash):
    if hashlib.sha256(image.read_bytes()).hexdigest() != expected_hash:
        raise ValueError("Imagem de inicialização divergente.")
    if (adb(serial, "shell", "getprop sys.boot_completed") != "1"
            or adb(serial, "shell", "getprop ro.boot.slot_suffix") != "_b"):
        raise ValueError("Android não está pronto no slot B.")
    path = str(image)
    if os.name != "nt":
        path = subprocess.check_output(["wslpath", "-w", path], text=True).strip()
    with (run / "iniciado.txt").open("x") as stream:
        stream.write(expected_hash + "\n")
    note(run, "Android pronto no slot B; pacote no cartão verificado.")
    adb(serial, "shell", "sync")
    adb(serial, "reboot", "bootloader")

    def fastboot(*args):
        return command("fastboot", "-s", serial, *args, timeout=45)

    if not wait_for(lambda: any(row.split() == [serial, "fastboot"]
                                for row in command("fastboot", "devices").splitlines()), 60):
        raise RuntimeError("O Motorola não apareceu no bootloader. Teste interrompido.")
    try:
        for key, expected in (("product", "astro"), ("current-slot", "b"),
                              ("securestate", "flashing_unlocked"), ("slot-successful:b", "yes"),
                              ("slot-unbootable:b", "no")):
            if not re.search(re.escape(key) + r":\s*" + expected + r"\b", fastboot("getvar", key)):
                raise ValueError("Verificação do bootloader falhou: " + key)
        (run / "fastboot.txt").write_text(fastboot("boot", path))
        note(run, "Boot em memória aceito.")
    except (RuntimeError, ValueError):
        fastboot("reboot")
        raise


def aguardar_diagnostico(run, serial, timeout_seconds=260):
    def android_ready():
        try:
            return (adb(serial, "get-state") == "device"
                    and adb(serial, "shell", "getprop sys.boot_completed") == "1")
        except (RuntimeError, subprocess.TimeoutExpired):
            return False

    if wait_for(android_ready, timeout_seconds):
        note(run, "Android completou o boot.")
        print("Android voltou. " + collect(run, serial=serial))
    else:
        raise RuntimeError("Retorno não confirmado. Preserve o cartão e use 'coletar' pelo leitor.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("acao", nargs="?", default="verificar",
                     choices=["verificar", "preparar", "testar", "coletar", "resumo"])
    cli.add_argument("id", nargs="?")
    cli.add_argument("--cartao", type=Path, help="pasta ASTRODIAG no leitor do PC (apenas coleta)")
    cli.add_argument("--autorizado", action="store_true", help="executar o boot temporário já autorizado")
    args = cli.parse_args()
    if args.acao in ("verificar", "preparar"):
        check_files()
        if args.acao == "verificar":
            print("Imagem compacta e kit de símbolos conferidos no PC.")
            return
        run = RUNS / uuid.uuid4().hex
        stage = run / "ASTRODIAG"
        stage.mkdir(parents=True)
        shutil.copyfile(KIT, stage / "stack.tar")
        (stage / "request.txt").write_bytes((run.name + "\n").encode("ascii"))
        print(f"ID {run.name}\nPasta pronta no PC: {stage}")
        return
    if not args.id or not re.fullmatch(r"[0-9a-f]{32}", args.id):
        cli.error("Informe o ID gerado por 'preparar'.")
    run = RUNS / args.id
    if not run.is_dir():
        cli.error("Execução desconhecida.")
    if args.acao == "testar":
        if not args.autorizado:
            cli.error("O boot temporário exige autorização do usuário e --autorizado.")
        try:
            run_trial(run)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            note(run, str(exc))
            raise
    elif args.acao == "coletar":
        print(collect(run, card=args.cartao, serial=None if args.cartao else phone()))
    else:
        print(summary(run))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Diagnóstico: {exc}")





