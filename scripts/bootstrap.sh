#!/usr/bin/env bash
# Adiciona os repositórios oficiais como submódulos e sobe a calculadora do regime regular.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -d .git ] || git init -q
for r in calculadora-rtc-regime-regular calculadora-rtc-simples-nacional calculadora-rtc-gerador-danfse; do
  [ -d "vendor/$r" ] || git submodule add -q "https://github.com/ReceitaFederal/$r" "vendor/$r"
done
git submodule update --init --depth 1

java -version 2>&1 | grep -q '"25' || { echo "Calculadora exige Java 25 (sdk install java 25-tem)"; exit 1; }

cd vendor/calculadora-rtc-regime-regular
./mvnw -q -DskipTests package
nohup java -jar target/*.jar > ../../calculadora.log 2>&1 &
echo "Calculadora subindo em http://localhost:8080/api/swagger-ui.html (log em calculadora.log)"
