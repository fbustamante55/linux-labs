#!/bin/bash
# Script para instalar Grafana en Linux
# by: Fabian Bustamante Aragon - Sistemas Operativos Avanzados, Semana 9
#
# Lo arme siguiendo la guia oficial de Grafana:
# https://grafana.com/docs/grafana/latest/setup-grafana/installation/debian/
#
# Para correrlo: bash instalar_grafana.sh

set -e   # si algo falla, que se detenga y no siga instalando a medias **muy importante**

echo "Iniciando instalacion de Grafana..."

# Primero se deben actualizar los paquetes e instalo lo que se necesita
# para poder descargar y agregar el repositorio
sudo apt-get update
sudo apt-get install -y apt-transport-https wget gnupg

# Descargo la llave GPG de Grafana. Esto sirve para que apt
# pueda comprobar que los paquetes si vienen de Grafana
sudo mkdir -p /etc/apt/keyrings
sudo wget -O /etc/apt/keyrings/grafana.asc https://apt.grafana.com/gpg-full.key
sudo chmod 644 /etc/apt/keyrings/grafana.asc

# Agrego el repositorio estable de Grafana a la lista de apt
echo "deb [signed-by=/etc/apt/keyrings/grafana.asc] https://apt.grafana.com stable main" | sudo tee /etc/apt/sources.list.d/grafana.list

# Vuelvo a actualizar para que apt vea el repo nuevo e instalo Grafana
sudo apt-get update
sudo apt-get install -y grafana

# Levanto el servicio y lo dejo habilitado para que arranque solo
sudo systemctl daemon-reload
sudo systemctl start grafana-server
sudo systemctl enable grafana-server

# Reviso que haya quedado corriendo
sudo systemctl status grafana-server --no-pager

echo ""
echo "Listo, Grafana quedo instalado."
echo "Se puede entrar desde http://localhost:3000"
echo "Usuario y contrasena por defecto: admin / admin (pide cambiarla al entrar)"
