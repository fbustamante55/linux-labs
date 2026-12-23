#!/bin/bash
# Cuenta los errores de syslog por servicio y dibuja una gráfica de texto.
# Espera fechas ISO (el servicio va en la tercera columna).
LOG=${1:-/var/log/syslog}
grep -i "error" "$LOG" | awk '{print $3}' | sed 's/\[.*//; s/:$//' | sort | uniq -c | sort -rn |
while read -r count service; do
    printf "%-22s | %s (%d)\n" "$service" "$(printf '#%.0s' $(seq 1 "$count"))" "$count"
done
