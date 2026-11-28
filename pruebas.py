#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pruebas de la IA (sin dependencias). Ejecuta: python3 pruebas.py"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ia


class TestCerebro(unittest.TestCase):
    def setUp(self):
        # usar un cerebro temporal para no tocar el real
        self.tmp = tempfile.TemporaryDirectory()
        ia.CEREBRO = os.path.join(self.tmp.name, "cerebro_test.json")
        self.ia = ia.CerebroIA(silencioso=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_aprende_palabras(self):
        self.ia.aprender("el sol brilla en el cielo azul", guardar=False)
        self.assertIn("sol", self.ia.palabras)
        self.assertIn("cielo", self.ia.palabras)
        self.assertEqual(self.ia.frases, ["el sol brilla en el cielo azul"])

    def test_no_duplica_frases(self):
        for _ in range(3):
            self.ia.aprender("el sol brilla en el cielo azul", guardar=False)
        self.assertEqual(len(self.ia.frases), 1)
        self.assertGreater(len(self.ia.trans4), 0)

    def test_aprende_varias_frases(self):
        self.ia.aprender("Hola mundo bello. El gato duerme mucho. La luna brilla hoy.",
                         guardar=False)
        self.assertEqual(len(self.ia.frases), 3)

    def test_ignora_frases_muy_cortas(self):
        self.ia.aprender("Hola. Sí. No.", guardar=False)
        self.assertEqual(len(self.ia.frases), 0)

    def test_persistencia(self):
        self.ia.aprender("el zorro corre por el bosque verde", guardar=True)
        otro = ia.CerebroIA(silencioso=True)
        self.assertIn("zorro", otro.palabras)
        self.assertEqual(len(otro.frases), 1)
        self.assertGreater(otro.pasos, 0)

    def test_generar_sin_datos(self):
        self.assertIn("Enséñame", self.ia.generar())

    def test_generar_con_datos(self):
        self.ia.aprender("el sol brilla en el cielo azul y el mar canta", guardar=False)
        texto = self.ia.generar(20)
        self.assertTrue(texto.endswith("."))
        self.assertGreater(len(texto), 3)
        self.assertEqual(texto[0], texto[0].upper())

    def test_respuesta_relevante(self):
        self.ia.aprender("El zorro vive en el bosque verde. La luna brilla en la noche.",
                         guardar=False)
        r = self.ia.responder("donde vive el zorro")
        self.assertIn("zorro", r.lower())

    def test_saludo(self):
        self.assertIn("Hola", self.ia.responder("hola"))

    def test_guardado_atomico(self):
        self.ia.aprender("texto de prueba para guardar", guardar=True)
        self.assertTrue(os.path.exists(ia.CEREBRO))
        self.assertFalse(os.path.exists(ia.CEREBRO + ".tmp"))

    def test_cerebro_danado_no_rompe(self):
        with open(ia.CEREBRO, "w", encoding="utf-8") as f:
            f.write("{esto no es json")
        nuevo = ia.CerebroIA(silencioso=True)
        self.assertEqual(len(nuevo.frases), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
