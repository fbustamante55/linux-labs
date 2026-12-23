# Laboratorios de Linux

Scripts de Bash y Python del curso Sistemas Operativos Avanzados (SC-607, Universidad Fidélitas).

| Script | Qué hace |
|---|---|
| `scripts/respaldo.py` | Respalda por SSH los logs de un servidor remoto, verifica la copia y envía un informe |
| `scripts/backup.sh` | Copia archivos `.txt` con la fecha en el nombre |
| `scripts/analizar_syslog.sh` | Cuenta los errores de syslog por servicio y dibuja una gráfica de texto |
| `scripts/instalar_grafana.sh` | Instala Grafana en Ubuntu desde el repositorio oficial |

## respaldo.py

1. Busca en el servidor los `.log` y `.txt` con más de 60 minutos.
2. Los comprime allá y trae el archivo con `scp`.
3. Compara el SHA-256, prueba el tar y cuenta los archivos.
4. Borra los originales **solo si la verificación pasa**.
5. Guarda un informe y, si hay correo configurado, lo envía.

Se configura con variables de entorno:

```bash
export EQUIPO_B="usuario@servidor"
export DIR_REMOTO="/ruta/de/los/logs"
export PUERTO_B=22                  # opcional
export ANTIGUEDAD_MIN=60            # opcional
export CORREO_DE="origen@example.com"     # opcional
export CORREO_PARA="destino@example.com"  # opcional
python3 scripts/respaldo.py
```

Necesita acceso por llave SSH. Para el correo, la contraseña de aplicación va en `~/.respaldo_smtp` con permisos 600, nunca en el código.

## backup.sh

```bash
mkdir -p ~/practica_shell/original ~/practica_shell/backup
bash scripts/backup.sh
```

**Cuidado:** al final borra de la carpeta `original` los `.txt` con más de 7 días. Las copias de `backup` no se borran.

Para correrlo cada medianoche con cron:

```
0 0 * * * ~/practica_shell/backup.sh
```

## analizar_syslog.sh

```bash
bash scripts/analizar_syslog.sh              # usa /var/log/syslog
bash scripts/analizar_syslog.sh otro.log
```

Espera fechas en formato ISO, con el servicio en la tercera columna.

## instalar_grafana.sh

```bash
sudo bash scripts/instalar_grafana.sh
```

Grafana queda en el puerto 3000. Hay que cambiar la contraseña inicial al entrar.
