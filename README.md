# EstiloNFS — Asfalto & Carroçal

Jogo de corrida em mapa aberto, estilo Need for Speed Underground 2, feito no **Godot 4.7.2** para Android. Projeto de aprendizado, sem publicação.

## O que já tem (versão 0.8)
- **Só a cidade de Quixadá**, em tamanho real (15 × 10 km), com o Açude do Cedro, a Galinha Choca e a chegada pela BR-122.
- **1.358 comércios e serviços com nome real** na fachada mais próxima do ponto do cadastro, 22 postos com nome, 27 praças com o contorno do mapa e a linha do trem.
- **Casas nas coordenadas reais**: cerca de 20 mil construções, com contorno, altura e cor do telhado reais. O cadastro (Overture/OpenStreetMap/Google/Microsoft) é conferido com satélite: o que o satélite não confirma sai, e o que falta entra. Portas, janelas e cor das paredes são geradas no estilo da região.
- **Chão com a cor real** do satélite CBERS-4A (4 m por ponto) e viadutos com rampas suaves.
- **Açude do Cedro** refeito a partir de fotos: barragem em curva no contorno real do mapa, piso de cerâmica, gradil, colunas com correntes, torre das comportas, sangradouro, Pedra Faladeira e a mata do lado de baixo. Dá para dirigir por cima. No menu, escolha **seco** (padrão) ou **com água**.
- **Trechos conferidos com fotos de rua** (dezembro de 2025): estrada do Cedro (portal, bloquete, túnel de árvores), subida da barragem, chalé, Peixada Recanto, Boteco Meu Sertão, a rua do bairro sul e a rua de calçamento ao lado. No resto da cidade não há foto livre: posição, tamanho e telhado são reais, a fachada é aproximada.
- **Casarões do Cedro**: galpões de pedra, chalé da administração, casarões e portal de entrada. As fachadas dos casarões são uma aproximação no estilo da época, não cópias.
- **Pedra da Galinha Choca** em tamanho real, com cabeça, corpo e rabo nas posições do mapa.
- Três pisos com aderência, som e poeira próprios:

| Piso | Ambiente |
|---|---|
| Asfalto | cidade e rodovia, comércio, prédios, muito tráfego |
| Calçamento | bairros de casas de platibanda e telhado de barro |
| Carroçal | sítios com alpendre, cercados com bois, bodes e cavalos, caatinga |

- **BR-122 com dados reais**: pista estreita e sem acostamento, marcos de km, curvas sinalizadas e limites.
- **GPS**: botão MAPA (ou toque no minimapa, ou tecla M) abre o mapa inteiro; toque num ponto ou escolha na lista, veja distância e tempo e inicie. A rota respeita a mão das ruas, avisa cada curva com o nome da rua e recalcula se você sair dela.
- Sensibilidade do giro ajustável no menu (1 a 10).
- **Carros reais**: Fiat Uno, VW Gol, Chevette, Fusca, Kombi, Hilux e Skyline R34. O Uno pode levar **escada no teto**: sem ela chega a 160 km/h, com ela a 680 km/h.
- **Tráfego com ou sem** (menu). Os carros nascem longe ou fora de vista e nunca avançam sobre o jogador.
- **Efeitos de velocidade**: câmera que abre e recua, borrão nas bordas, riscos de vento, poeira e tremor.
- Nitro, freio de mão, 3 câmeras, minimapa, dia e noite, tráfego que segue as ruas.

## Abrir
Godot 4.7.2 → *Importar* → `game/project.godot`. Para o APK: *Projeto → Exportar → Android*.

Controles no PC: setas ou WASD, Espaço (freio de mão), Shift (nitro), C (câmera), M (mapa), R (voltar à pista), Esc (menu). Controle de videogame também funciona.

## Estrutura
- `game/scripts/` — `mundo.gd` (mapa em blocos de 512 m), `marcos.gd` (barragem, Galinha, placas), `carro.gd` (física), `trafego.gd`, `estrada.gd` (placas, postos, passarelas, radares), `gps.gd` (rota), `mapa_gps.gd` (tela do mapa), `hud.gd`, `principal.gd` (céu, câmera, menu), `rapidez.gd` (efeitos de velocidade), `teste.gd` (fotos e piloto automático).
- `game/data/mundo.bin` — mapa pronto; `estrada.json` — sinalização; `malha.bin` — ruas do GPS. Todos gerados pelas ferramentas.
- `tools/` — geradores em Python: `baixar_overture.py`, `gerar_mundo.py` (chama `quixada.py`, `estrada_gps.py` e `cedro.py`), `baixar_satelite.py`, `satelite.py` e `casas.py` (construções conferidas por satélite), `carros_reais.py` (prepara os carros), `modelos.py` (Blender/bpy), `sons.py`, `baixar_texturas.py`, `atlas.py` (portas, janelas e folhagem), `importar.py` (compressão e mipmaps; rode após trocar texturas).

## Limites conhecidos
- A altura dos viadutos é estimada (cerca de 6 m por nível); o mapa só informa onde eles estão.
- Os semáforos funcionam, mas o tráfego ainda não obedece a eles.
- O tipo de piso vem do mapa quando existe; nas outras ruas é estimado pela cor no satélite (acerto de cerca de 83% entre terra e pavimento no interior).
- As fachadas não são cópias das casas reais: imagens de satélite não mostram a frente das casas.
- A altura do relevo usa dados de 30 m, então pedras menores ficam suavizadas.

## Próximas versões
Corridas (circuito, sprint, drag, drift) → garagem e personalização → carreira.

## Créditos
Mapa © colaboradores do OpenStreetMap e Overture Maps Foundation (ODbL). Relevo SRTM/NASA. Texturas Poly Haven (CC0).
Satélite CBERS-4A/WPM: INPE. Alturas: Google Open Buildings 2.5D Temporal (CC BY 4.0).
Referência das ruas: 712 fotos do Panoramax, produção “Patricia UFBA”, CC BY-SA 4.0 (usadas só para observar; `tools/fotos_quixada.json` traz as posições delas, sob a mesma licença). Nenhuma foto está no jogo.

Catedral, praça, CEP e Pedra do Cruzeiro: medidos em três fotos enviadas pelo dono do projeto (`tools/catedral.py`, `tools/cruzeiro.py`; rode os dois depois de `gerar_mundo.py`). As fotos não estão no repositório nem no jogo.

Modelos de carros, Sketchfab, CC BY 4.0 (modificados: malha simplificada, rodas separadas, pintura trocável; escada adicionada ao Uno):

| Carro | Autor | Origem |
|---|---|---|
| Fiat Uno 2001 | B.M.A | https://sketchfab.com/3d-models/cf685e42e7b54f348f6d5c145f1175dc |
| Gol G1 | egomes | https://sketchfab.com/3d-models/031c89966cd445e4ab1f8dda45f35dc0 |
| Chevette SL 76 | Laerte.Hubaleque | https://sketchfab.com/3d-models/2322139894c545b6838000f08d853662 |
| Fusca | soujagah | https://sketchfab.com/3d-models/cb6e82e73386448fb3b4e2dd25255a5e |
| Kombi | winterborn | https://sketchfab.com/3d-models/d34fd744db1c4f84ad40c854ddbff9e9 |
| Hilux | David_Holiday | https://sketchfab.com/3d-models/417915f419f945c8a424b2a7943eb25a |
| Skyline R34 | Lexyc16 | https://sketchfab.com/3d-models/ff8fb2251dfa4bb9979e7022c5a6666c |
| Ônibus | own.guest | https://sketchfab.com/3d-models/14fe03d792914d51b6c6250b393c44fd |
| Caminhão | DanielZhabotinsky | https://sketchfab.com/3d-models/663a0953c038434a918cb85725c88ffa |
