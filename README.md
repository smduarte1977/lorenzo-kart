# Voz offline dos apps do Lorenzo

Pacotes com as falas da professora (voz Francisca, pt-BR, rate -8%) usadas pelo hub
4bimestre-lorenzo.vercel.app quando está sem internet.
Cada fala é uma frase; `voz.json` liga o hash FNV-1a da frase ao pacote, posição e tamanho.

## Como gerar pacotes novos (quando uma matéria mudar)
1. `ferramentas/harvest.py`: abre o app (Português/Matemática) no Chrome e lista todas as frases (usa `pieces.js`, mesma regra do service worker do hub).
2. `ferramentas/gen.py`: grava cada frase com edge-tts (Francisca, -8%); depois recomprimir para 32 kbps sem silêncio e empacotar em arquivos de até 15 MB (`voz-N.bin` + `voz.json`).
3. Subir em `voz/vN/` nesta branch e trocar o commit em `offline.json` do projeto Vercel 4bimestre-lorenzo. O hub mostra "Existem novas atualizações" sozinho.
