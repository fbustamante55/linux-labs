#!/usr/bin/env python3
"""
Caso Simulación #2 - Sistemas Operativos Avanzados
Respaldo remoto automatizado:
  Equipo A: Kali Linux (WSL), ejecuta este programa con cron
  Equipo B: Ubuntu Server (VirtualBox), contiene los logs
  A -> SSH (llave ed25519) -> B
  1. Busca archivos .log/.txt con más de N minutos de antigüedad en un directorio de B
  2. Los comprime en B (nombre con fecha y hora)
  3. Trae el comprimido a una carpeta segura en A (scp)
  4. Verifica el respaldo (SHA-256 + integridad del tar + cantidad de archivos)
  5. Solo si la verificación es correcta, borra los archivos originales en B
  6. Genera un informe, lo guarda y lo envía por correo
Se ejecuta automáticamente con cron en el equipo A.
"""
import datetime
import hashlib
import os
import shlex
import smtplib
import socket
import subprocess
import sys
from email.message import EmailMessage
from pathlib import Path

# ===================== CONFIGURACIÓN =====================
EQUIPO_B = os.environ.get("EQUIPO_B", "")  # usuario@servidor
PUERTO_B = int(os.environ.get("PUERTO_B", "22"))
LLAVE_SSH = os.environ.get("LLAVE_SSH", str(Path.home() / ".ssh" / "id_ed25519"))
DIR_REMOTO = os.environ.get("DIR_REMOTO", "")  # carpeta de logs en B
ANTIGUEDAD_MIN = int(os.environ.get("ANTIGUEDAD_MIN", "60"))
DIR_RESPALDO = Path.home() / "respaldos_seguros"  # carpeta segura en A
DIR_INFORMES = DIR_RESPALDO / "informes"

SMTP_SERVIDOR = "smtp.gmail.com"
SMTP_PUERTO = 587
CORREO_DE = os.environ.get("CORREO_DE", "")
CORREO_PARA = os.environ.get("CORREO_PARA", "")
ARCHIVO_CLAVE_SMTP = Path.home() / ".respaldo_smtp"  # contraseña de aplicación (chmod 600)
# =========================================================

SSH_OPTS = ["-i", LLAVE_SSH, "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
            "-o", f"Port={PUERTO_B}"]
informe = []


def log(msg):
    linea = f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(linea)
    informe.append(linea)


def ssh(comando):
    """Ejecuta un comando en el equipo B y devuelve (código, salida, error)."""
    r = subprocess.run(["ssh", *SSH_OPTS, EQUIPO_B, comando],
                       capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def sha256_local(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def enviar_correo(asunto, cuerpo):
    if not (CORREO_DE and CORREO_PARA):
        print("Correo sin configurar: el informe queda solo en disco.")
        return
    try:
        clave = ARCHIVO_CLAVE_SMTP.read_text().replace(" ", "").strip()
        msg = EmailMessage()
        msg["Subject"] = asunto
        msg["From"] = CORREO_DE
        msg["To"] = CORREO_PARA
        msg.set_content(cuerpo)
        with smtplib.SMTP(SMTP_SERVIDOR, SMTP_PUERTO, timeout=20) as s:
            s.starttls()
            s.login(CORREO_DE, clave)
            s.send_message(msg)
        print("Informe enviado por correo.")
    except Exception as e:
        print(f"ERROR enviando correo: {e}")


def respaldo():
    ahora = datetime.datetime.now()
    sello = ahora.strftime("%Y-%m-%d_%H-%M-%S")
    host_b = EQUIPO_B.split("@")[-1]
    nombre_tar = f"respaldo_logs_{host_b}_{sello}.tar.gz"
    tar_remoto = f"/tmp/{nombre_tar}"
    lista_remota = f"/tmp/lista_respaldo_{sello}.txt"
    tar_local = DIR_RESPALDO / nombre_tar
    q = shlex.quote

    DIR_RESPALDO.mkdir(parents=True, exist_ok=True)
    DIR_RESPALDO.chmod(0o700)                       # carpeta segura: solo el dueño
    DIR_INFORMES.mkdir(parents=True, exist_ok=True)

    log(f"Inicio de respaldo: {EQUIPO_B}:{DIR_REMOTO} (archivos > {ANTIGUEDAD_MIN} min)")

    # 1. Buscar archivos .log / .txt con la antigüedad indicada
    cmd = (f"cd {q(DIR_REMOTO)} && "
           f"find . -maxdepth 1 -type f \\( -name '*.log' -o -name '*.txt' \\) "
           f"-mmin +{ANTIGUEDAD_MIN} -print0 > {lista_remota} && "
           f"tr '\\0' '\\n' < {lista_remota}")
    rc, out, err = ssh(cmd)
    if rc != 0:
        raise RuntimeError(f"No se pudo buscar en B: {err}")
    archivos = [a for a in out.splitlines() if a]
    if not archivos:
        ssh(f"rm -f {lista_remota}")
        log("No se encontraron archivos que cumplan el criterio. Nada que respaldar.")
        return "SIN ARCHIVOS"
    log(f"Archivos encontrados ({len(archivos)}):")
    for a in archivos:
        log(f"   - {a}")

    # 2. Comprimir en B y calcular hash
    rc, hash_remoto, err = ssh(
        f"cd {q(DIR_REMOTO)} && tar --null -czf {tar_remoto} -T {lista_remota} && "
        f"sha256sum {tar_remoto} | cut -d' ' -f1")
    if rc != 0:
        raise RuntimeError(f"Fallo al comprimir en B: {err}")
    log(f"Comprimido en B: {tar_remoto}")

    # 3. Trasladar a A
    r = subprocess.run(["scp", *SSH_OPTS, f"{EQUIPO_B}:{tar_remoto}", str(tar_local)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        ssh(f"rm -f {tar_remoto} {lista_remota}")
        raise RuntimeError(f"Fallo en scp: {r.stderr.strip()}")
    tar_local.chmod(0o600)
    log(f"Copiado a A: {tar_local} ({tar_local.stat().st_size} bytes)")

    # 4. Verificar respaldo
    hash_local = sha256_local(tar_local)
    prueba = subprocess.run(["tar", "-tzf", str(tar_local)], capture_output=True, text=True)
    dentro = [l for l in prueba.stdout.splitlines() if l]
    ok = (hash_local == hash_remoto and prueba.returncode == 0
          and len(dentro) == len(archivos))
    log(f"SHA-256 B: {hash_remoto}")
    log(f"SHA-256 A: {hash_local}")
    log(f"Archivos dentro del tar: {len(dentro)} / esperados: {len(archivos)}")
    if not ok:
        ssh(f"rm -f {tar_remoto} {lista_remota}")
        raise RuntimeError("Verificación FALLIDA. NO se borraron archivos en B.")
    log("Verificación correcta.")

    # 5. Borrar originales en B (solo los respaldados) y temporales
    rc, _, err = ssh(f"cd {q(DIR_REMOTO)} && xargs -0 rm -f < {lista_remota} && "
                     f"rm -f {tar_remoto} {lista_remota}")
    if rc != 0:
        raise RuntimeError(f"Respaldo OK pero falló el borrado en B: {err}")
    log(f"Eliminados {len(archivos)} archivos originales en B.")
    return "EXITOSO"


def main():
    if not (EQUIPO_B and DIR_REMOTO):
        sys.exit("Faltan las variables de entorno EQUIPO_B y DIR_REMOTO.")
    estado = "FALLIDO"
    try:
        estado = respaldo()
    except Exception as e:
        log(f"ERROR: {e}")
    log(f"Estado final: {estado}")

    cuerpo = "\n".join(informe)
    sello = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    DIR_INFORMES.mkdir(parents=True, exist_ok=True)
    (DIR_INFORMES / f"informe_{sello}.txt").write_text(cuerpo + "\n")
    enviar_correo(f"[Respaldo {socket.gethostname()}] {estado} - {sello}", cuerpo)
    sys.exit(0 if estado != "FALLIDO" else 1)


if __name__ == "__main__":
    main()
