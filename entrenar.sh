#!/usr/bin/env bash
# Entrena la IA desde cero con 30.000 pasos de entrenamiento.
set -e
cd "$(dirname "$0")"
python3 ia.py --olvidar
python3 ia.py --entrenar datos/cuentos.txt datos/ciencia.txt datos/poemas.txt --pasos 30000
echo
echo "✅ Listo. Ahora prueba:"
echo "   python3 ia.py --generar 60"
echo "   python3 ia.py --web"
