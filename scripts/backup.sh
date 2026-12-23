#!/bin/bash
SRC_DIR=~/practica_shell/original
BACKUP_DIR=~/practica_shell/backup
DATE=$(date +%Y%m%d)
for file in "$SRC_DIR"/*.txt; do
    filename=$(basename "$file" .txt)
    cp "$file" "$BACKUP_DIR/${filename}_$DATE.txt"
done
find "$SRC_DIR" -type f -name "*.txt" -mtime +7 -exec rm {} \;
