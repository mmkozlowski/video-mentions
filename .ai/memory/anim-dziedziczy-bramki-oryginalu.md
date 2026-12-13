---
name: anim-dziedziczy-bramki-oryginalu
description: Wariant <klip>--anim (rolka + warstwa ruchu) oblewa B2/B3 na błędach cięcia oryginału — rolki sprzed 08.12 nie mają zapisów bramek; najpierw poprawka cięć, potem animacje
metadata:
  type: project
---

Warstwa ruchu (`package.py <klip>--anim`, `motion_samples.render_full`) bierze gotową rolkę ze Studia 1:1. Rolki renderowane przed bramkami (08–09.12), np. o14-b1/o14-b3 (02.12) i ch-doram-6 (październik), nie mają `qa/<klip>.json` w żadnym worktree. Przy `--anim` bramki pierwszy raz je czytają i wychodzą stare błędy: wypełniacze („mmm”, „Tak”), falstarty, osierocone słowo-poprawka, układ M (ekran bez twarzy).

**Why:** 13.12 partia 01 animacji była gotowa, a stanęła na B2/B3 z powodów spoza animacji. Do MK nic nie idzie przed zielonymi bramkami.

**How to apply:** przed planowaniem animacji puść `qa_review.py` + `qa_independent.py` na ORYGINALE. Czerwone → najpierw poprawka cięć w gałęzi właściciela rolki, potem `--anim`; kotwice są słowami, animacje same przesuną się za cięciami. ADR: `.ai/decisions/2026-12-13-rolki-z-animacjami-wariant-anim.md`. Powiązane: [[pion-strefy-zakazane-reels]].
