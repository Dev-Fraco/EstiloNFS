# EstiloNFS — Asfalto & Carroçal

Jogo de corrida em mapa aberto, estilo Need for Speed Underground 2, feito no **Godot 4.7.2** para Android. Projeto de aprendizado, sem publicação.

## O que já tem (versão 0.1: dirigir e mapa aberto)
- **Rota real Fortaleza → Quixadá em escala 1:1**, 166,5 km: BR-116 e, a partir do km 72, BR-122 (é assim na vida real).
- Ruas, contorno das casas e relevo reais. Fachadas são geradas no estilo da região.
- **Açude do Cedro seco** com a barragem de 415 m de comprimento, 4 m de largura e 20 m de altura.
- **Pedra da Galinha Choca** em tamanho real, com cabeça, corpo e rabo nas posições do mapa.
- Três pisos com aderência, som e poeira próprios:

| Piso | Ambiente |
|---|---|
| Asfalto | cidade e rodovia, comércio, prédios, muito tráfego |
| Calçamento | bairros de casas de platibanda e telhado de barro |
| Carroçal | sítios com alpendre, cercados com bois, bodes e cavalos, caatinga |

- 5 carros fictícios, nitro, freio de mão, 3 câmeras, minimapa, dia e noite, tráfego que segue as ruas.

## Abrir
Godot 4.7.2 → *Importar* → `game/project.godot`. Para o APK: *Projeto → Exportar → Android*.

Controles no PC: setas ou WASD, Espaço (freio de mão), Shift (nitro), C (câmera), R (voltar à pista), Esc (menu). Controle de videogame também funciona.

## Estrutura
- `game/scripts/` — `mundo.gd` (mapa em blocos de 512 m), `marcos.gd` (barragem, Galinha, placas), `carro.gd` (física), `trafego.gd`, `hud.gd`, `principal.gd` (céu, câmera, menu), `teste.gd` (fotos e piloto automático).
- `game/data/mundo.bin` — mapa pronto, gerado pelas ferramentas.
- `tools/` — geradores em Python: `baixar_overture.py`, `gerar_mundo.py`, `modelos.py` (Blender/bpy), `sons.py`, `baixar_texturas.py`, `atlas.py` (portas, janelas e folhagem), `importar.py` (compressão e mipmaps; rode após trocar texturas).

## Limites conhecidos
- Viadutos e pontes ficam no nível do chão.
- O tipo de piso vem do mapa quando existe; nas outras ruas é estimado pela região e pela densidade de casas.
- A altura do relevo usa dados de 30 m, então pedras menores ficam suavizadas.

## Próximas versões
Corridas (circuito, sprint, drag, drift) → garagem e personalização → carreira.

## Créditos
Mapa © colaboradores do OpenStreetMap e Overture Maps Foundation (ODbL). Relevo SRTM/NASA. Texturas Poly Haven (CC0).
