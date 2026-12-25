class_name Gps
extends Node
## Malha real de ruas (malha.bin) e calculo de rota em segundo plano.
const CEL := 4096.0
const VEL := [80.0, 65.0, 50.0, 42.0, 30.0, 34.0, 20.0, 22.0]
const PESO := [1.0, 1.06, 1.18, 1.3, 1.6, 1.7, 2.6, 2.4]
var XY := PackedVector2Array(); var T := PackedByteArray(); var nt := 0; var nomes: PackedStringArray; var cab := PackedInt32Array(); var pxo := PackedInt32Array(); var via := PackedInt32Array(); var malha := AStar2D.new()
var celulas := {}          # Vector2i -> [indices de trechos, {grupo: pontos aos pares}]
var pronto := false; var _tarefa := -1; var _calc := -1; var _res = null
var rota := {}; var destino = null; var nome_dest := ""; var i_at := 0; var falta := 0.0; var desvio := 0.0; var prox := {}; var _fora := 0.0; var ativo := false; var _ult: Array = []; var _falhou := false
signal mudou
signal chegou
func _ready() -> void: process_mode = Node.PROCESS_MODE_ALWAYS; _tarefa = WorkerThreadPool.add_task(_carregar)
func _exit_tree() -> void:
	if _tarefa >= 0: WorkerThreadPool.wait_for_task_completion(_tarefa)
	if _calc >= 0: WorkerThreadPool.wait_for_task_completion(_calc)
func _carregar() -> void:
	var f := FileAccess.open("res://data/malha.bin", FileAccess.READ); var tam := f.get_32(); var d := f.get_buffer(f.get_length() - 4).decompress(tam, FileAccess.COMPRESSION_DEFLATE); var n := d.decode_u32(0); nt = d.decode_u32(4); var tn := d.decode_u32(8)
	var fl := d.slice(12, 12 + n * 8).to_float32_array(); XY.resize(n); for i in n: XY[i] = Vector2(fl[i * 2], fl[i * 2 + 1])
	T = d.slice(12 + n * 8, 12 + n * 8 + nt * 20); nomes = d.slice(d.size() - tn).get_string_from_utf8().split("\n")
	malha.reserve_space(n); cab.resize(n); cab.fill(-1); pxo.resize(0); var peso := PackedFloat32Array(); peso.resize(n); peso.fill(9.0)
	for t in nt:
		var o := t * 20; var w: float = PESO[T[o + 16]] * [1.0, 1.2, 1.7][T[o + 17]]
		for q in corrente(t): peso[q] = minf(peso[q], w)
	for i in n: malha.add_point(i, XY[i], peso[i])
	for t in nt:
		var c := corrente(t); var mao := T[t * 20 + 18] & 1 == 0; var o := t * 20; var vis := {}
		for e in [0, c.size() - 1]: via.append(t); pxo.append(cab[c[e]]); cab[c[e]] = via.size() - 1
		var cl := T[o + 16]; var g: int = (0 if cl <= 1 else 1 if cl <= 3 else 2) * 4 + (3 if T[o + 18] & 2 else T[o + 17])
		for j in c.size():
			if j: malha.connect_points(c[j - 1], c[j], mao)
			vis[Vector2i(floori(XY[c[j]].x / CEL), floori(XY[c[j]].y / CEL))] = 1
		for k: Vector2i in vis:
			if not celulas.has(k): celulas[k] = [PackedInt32Array(), {}]
			celulas[k][0].append(t); var G: Dictionary = celulas[k][1]; var L: PackedVector2Array = G.get(g, PackedVector2Array())
			for j in range(1, c.size()): L.append(XY[c[j - 1]] - Vector2(k) * CEL); L.append(XY[c[j]] - Vector2(k) * CEL)
			G[g] = L
	pronto = true
func corrente(t: int) -> PackedInt32Array:
	var o := t * 20; var m := T.decode_u32(o + 8); var r := PackedInt32Array([T.decode_u32(o)])
	for i in T.decode_u16(o + 12): r.append(m + i)
	r.append(T.decode_u32(o + 4)); return r
func nome_via(t: int) -> String:
	var n := nomes[T.decode_u16(t * 20 + 14)]; return n if n != "" else ["Rodovia", "Avenida", "Avenida", "Rua", "Rua sem nome", "Estrada", "Rua de acesso", "Estrada de terra"][T[t * 20 + 16]]
## via mais proxima: {t, j, p, d}
func perto(g: Vector2, dir := Vector2.ZERO) -> Dictionary:
	var r := {}; var m := 1e18
	for raio: float in [300.0, 1500.0, 6000.0]:
		for cx in range(floori((g.x - raio) / CEL), floori((g.x + raio) / CEL) + 1):
			for cz in range(floori((g.y - raio) / CEL), floori((g.y + raio) / CEL) + 1):
				if not celulas.has(Vector2i(cx, cz)): continue
				for t: int in celulas[Vector2i(cx, cz)][0]:
					var o := t * 20; var A := XY[T.decode_u32(o)]; var nm := T.decode_u16(o + 12)
					if nm == 0 and A.distance_squared_to(g) > m * 4 + 4e6: continue
					var c := corrente(t); var mu := T[o + 18] & 1 == 1
					for j in c.size() - 1:
						var q := Geometry2D.get_closest_point_to_segment(g, XY[c[j]], XY[c[j + 1]]); var d := q.distance_to(g)
						if dir != Vector2.ZERO: var al := dir.dot((XY[c[j + 1]] - XY[c[j]]).normalized()); d += (1 - (al if mu else absf(al))) * 7.0
						if d < m: m = d; r = {t = t, j = j, p = q, d = q.distance_to(g)}
		if not r.is_empty(): break
	return r
func ir_para(g: Vector2, nome: String, de: Vector2, dir: Vector2) -> void:
	if not pronto: return
	destino = g; nome_dest = nome; _ult = [de, dir]; _falhou = false; _pedir()
func _pedir() -> void:
	if _calc >= 0: return
	_calc = WorkerThreadPool.add_task(_calcular.bind(_ult[0], _ult[1], destino, nome_dest))
func limpar() -> void: destino = null; rota = {}; prox = {}; ativo = false; mudou.emit()
func ocupado() -> bool: return _calc >= 0
func _process(_dt: float) -> void:
	if _tarefa >= 0 and WorkerThreadPool.is_task_completed(_tarefa): WorkerThreadPool.wait_for_task_completion(_tarefa); _tarefa = -1; mudou.emit()
	if _calc >= 0 and WorkerThreadPool.is_task_completed(_calc):
		WorkerThreadPool.wait_for_task_completion(_calc); _calc = -1
		if destino == null: return
		if _res == null or _res.dest != destino:
			if _res != null: _pedir()
			else: _falhou = true; rota = {}
		else: rota = _res; i_at = 0; falta = rota.total; prox = rota.man[0]; desvio = 0.0; _fora = 0.0
		mudou.emit()
func falhou() -> bool: return _falhou
func _calcular(de: Vector2, dir: Vector2, para: Vector2, nome: String) -> void:
	_res = null; var a := perto(de, dir); var b := perto(para)
	if a.is_empty() or b.is_empty(): return
	var ca := corrente(a.t); var cb := corrente(b.t); var frente := (T[a.t * 20 + 18] & 1 == 1) or dir.dot(XY[ca[a.j + 1]] - XY[ca[a.j]]) >= 0; var ini := ca[a.j + 1] if frente else ca[a.j]
	var melhor := PackedInt64Array(); var custo := 1e18; var op := [cb[b.j]] if T[b.t * 20 + 18] & 1 else [cb[b.j], cb[b.j + 1]]
	for f: int in op:
		var ids := malha.get_id_path(ini, f)
		if ids.is_empty(): continue
		var s := 0.0; for i in range(1, ids.size()): s += XY[ids[i]].distance_to(XY[ids[i - 1]]) * malha.get_point_weight_scale(ids[i])
		s += XY[f].distance_to(b.p)
		if s < custo: custo = s; melhor = ids
	if melhor.is_empty(): return
	# passou do ponto na mesma rua: remove o ultimo pedaco
	if melhor.size() > 1 and ((melhor[-1] == cb[b.j] and melhor[-2] == cb[b.j + 1]) or (melhor[-1] == cb[b.j + 1] and melhor[-2] == cb[b.j])): melhor.remove_at(melhor.size() - 1)
	var P := PackedVector2Array([a.p]); for i in melhor: P.append(XY[i])
	P.append(b.p); var ac := PackedFloat32Array([0.0]); for i in range(1, P.size()): ac.append(ac[i - 1] + P[i].distance_to(P[i - 1]))
	var seg := 0.0; var man := []; var vt := PackedInt32Array(); vt.resize(P.size()); vt.fill(a.t); var at: int = a.t
	for i in range(1, melhor.size()):
		# de qual via e o trecho melhor[i-1] -> melhor[i]
		var e := cab[melhor[i - 1]]
		while e >= 0:
			var c := corrente(via[e])
			if (c[0] == melhor[i - 1] and c[1] == melhor[i]) or (c[-1] == melhor[i - 1] and c[-2] == melhor[i]): at = via[e]; break
			e = pxo[e]
		vt[i + 1] = at; var o := at * 20; var ve: float = T[o + 19] if T[o + 19] else VEL[T[o + 16]]; seg += (ac[i + 1] - ac[i]) / (minf(ve, 85.0) * .8 / 3.6)
	for i in range(1, melhor.size() - 1):
		var grau := 0; var e := cab[melhor[i]]
		while e >= 0: grau += 1; e = pxo[e]
		if grau < 3: continue
		var s: float = ac[i + 1]; var p := P[i + 1]; var an := rad_to_deg((p - em(P, ac, s - 13)).angle_to(em(P, ac, s + 15) - p)); var troca: bool = vt[i + 1] != vt[i + 2] and T.decode_u16(vt[i + 1] * 20 + 14) != T.decode_u16(vt[i + 2] * 20 + 14)
		if absf(an) < 32 and not (troca and absf(an) > 11): continue
		var tx := ("Vire à direita" if an > 0 else "Vire à esquerda") if absf(an) >= 32 else ("Mantenha-se à direita" if an > 0 else "Mantenha-se à esquerda")
		if absf(an) > 150: tx = "Faça o retorno"
		if T[vt[i + 2] * 20 + 18] & 4 and absf(an) < 60: tx = "Pegue a alça à direita" if an > 0 else "Pegue a alça à esquerda"
		if man.size() and s - man[-1].s < 28:
			if absf(an) > absf(man[-1].an): man[-1] = {s = s, an = an, tx = tx, via = nome_via(vt[i + 2]), p = p}
		else: man.append({s = s, an = an, tx = tx, via = nome_via(vt[i + 2]), p = p})
	man.append({s = ac[-1], an = 0.0, tx = "Chegada", via = nome, p = b.p}); _res = {pts = P, ac = ac, total = ac[-1], tempo = seg, man = man, dest = para}
static func em(P: PackedVector2Array, ac: PackedFloat32Array, s: float) -> Vector2:
	s = clampf(s, 0, ac[-1]); var i := clampi(ac.bsearch(s) - 1, 0, P.size() - 2); return P[i].lerp(P[i + 1], clampf((s - ac[i]) / maxf(ac[i + 1] - ac[i], .001), 0, 1))
## acompanha o carro; recalcula se sair da rota
func seguir(g: Vector2, dir: Vector2, dt: float, vel: float) -> void:
	if not ativo or rota.is_empty(): return
	var P: PackedVector2Array = rota.pts; var ac: PackedFloat32Array = rota.ac; var m := 1e18; var s := 0.0; var im := i_at
	for i in range(maxi(i_at - 4, 0), P.size() - 1):
		if ac[i] > ac[i_at] + 700: break
		var q := Geometry2D.get_closest_point_to_segment(g, P[i], P[i + 1]); var d := q.distance_to(g)
		if d < m - .5: m = d; im = i; s = ac[i] + P[i].distance_to(q)
	desvio = m; _ult = [g, dir]
	if m < 45: i_at = im; falta = rota.total - s; _fora = 0.0
	else:
		_fora += dt
		if _fora > 2.0 and _calc < 0: _fora = -3.0; _pedir()
		return
	for x in rota.man:
		if x.s > s + 4: prox = x; break
	if falta < 38 and vel < 200: ativo = false; destino = null; rota = {}; prox = {}; chegou.emit(); mudou.emit()
func dist_txt(d: float) -> String: return "%d m" % (roundi(d / 10) * 10) if d < 950 else ("%.1f km" % (d / 1000)).replace(".", ",")
