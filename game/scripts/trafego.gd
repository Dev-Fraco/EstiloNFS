class_name Trafego
extends Node3D
## Carros que seguem as ruas reais. Quantidade conforme a via: cidade cheia, interior vazio.
const CORES := [Color(.8, .8, .8), Color(.12, .12, .13), Color(.45, .46, .48), Color(.7, .7, .68), Color(.35, .04, .04), Color(.05, .12, .3), Color(.55, .48, .35), Color(.1, .25, .15)]
const FROTA := [["uno", 26], ["gol", 24], ["hilux", 12], ["chevette", 9], ["fusca", 7], ["kombi", 7]]
var mundo: Mundo; var jogador: Carro; var carros: Array = []; var limite := 26; var _t := 0.0; var noite := 0.0; var meta := 0
var ligado := true: # opcao do menu: sem trafego o unico veiculo e o do jogador
	set(v): ligado = v; if not v: limpar()
var perto_min := 1e9; var surgiu_min := 1e9 # medidos pelos testes
func limpar() -> void:
	for c in carros: c.no.queue_free()
	carros.clear()
func mover(d: Vector3) -> void:
	for c in carros: c.no.position += d; c.no.reset_physics_interpolation()
func abrir_espaco(p: Vector3, r := 45.0) -> void: # tira os carros de onde o jogador vai reaparecer
	for i in range(carros.size() - 1, -1, -1):
		if carros[i].no.position.distance_to(p) < r: _tirar(i)
func _tirar(i: int) -> void: carros[i].no.queue_free(); carros.remove_at(i)
func _a_vista(p: Vector3) -> bool: var cam := get_viewport().get_camera_3d(); return cam != null and cam.is_position_in_frustum(p + Vector3.UP)
## Distancia em que um carro novo ja nao chama atencao: longe na estrada, menos na cidade (casas tapam), mais quando se anda rapido
func _dist_segura() -> float: return clampf(maxf(230.0 if jogador.piso.urbano else 340.0, jogador.linear_velocity.length() * 5.0), 230, 800)
func _physics_process(dt: float) -> void:
	if not ligado or not jogador or jogador.freeze: return
	var g := mundo.global2d(jogador.global_position); _t -= dt
	if _t < 0:
		_t = .15; var p := jogador.piso; meta = limite if p.urbano and p.tipo == 0 else int(limite * .6) if p.urbano and p.tipo == 1 else int(limite * .5) if p.via >= 0 and p.via <= 2 else 3
		if carros.size() < meta: _nascer(g)
	var P := jogador.global_position; var VJ := jogador.linear_velocity; var fj := -jogador.global_transform.basis.z; var ds := _dist_segura()
	for i in range(carros.size() - 1, -1, -1):
		var c: Dictionary = carros[i]; var no: RigidBody3D = c.no; var d := no.position.distance_to(P); var vista := d < 420 and _a_vista(no.position)
		# so some quem esta longe ou fora do campo de visao
		if d > ds + 420 or (not vista and ((d > 170 and (no.position - P).dot(fj) < 0) or (d > 60 and (c.morto > 7 or c.preso)))): _tirar(i); continue
		if not no.freeze: c.morto += dt; continue
		_andar(c, dt, P, VJ, d)
func _nascer(g: Vector2) -> void:
	var fr := -jogador.global_transform.basis.z; var af := atan2(fr.z, fr.x); var vp: int = jogador.piso.via; var principal := vp >= 0 and vp <= 3; var ds := _dist_segura(); var vel := jogador.linear_velocity.length()
	for tent in 20:
		# a maioria nasce bem a frente, na mesma categoria de via; andando devagar, alguns chegam por tras
		var tras := vel < 16 and randf() < .3; var foco := not tras and randf() < .8; var a := af + PI + randf_range(-.5, .5) if tras else af + randf_range(-.35, .35) if foco else randf() * TAU; var q := g + Vector2.from_angle(a) * (randf_range(110, 230) if tras else randf_range(ds + 20, ds + 330)); var b = mundo.blocos.get(Mundo.chave(q))
		if not b or b.vias.is_empty(): continue
		var i := -1; var s := 0.0; var pq := q - Vector2(b.k) * Mundo.CS; var md := 70.0 if foco or tras else 160.0
		for t in b.vias.size():
			var w: Dictionary = b.vias[t]
			if w.cl >= 6 or (foco and principal and w.cl > 3) or not w.caixa.grow(md).has_point(pq): continue
			var ac := 0.0
			for j in w.p.size() - 1:
				var e := Geometry2D.get_closest_point_to_segment(pq, w.p[j], w.p[j + 1]); var dd := e.distance_to(pq)
				if dd < md: md = dd; i = t; s = ac + e.distance_to(w.p[j])
				ac += w.p[j].distance_to(w.p[j + 1])
		if i < 0: continue
		var v: Dictionary = b.vias[i]
		if v.sf == 2 and randf() < .7: continue
		var r := randf(); var n := "onibus" if v.cl <= 3 and v.fl & 4 and r < .08 else "caminhao" if v.cl <= 2 and r < (.08 if v.fl & 4 else .28) else _sorteio()
		var J := Carro.medidas(n); var c := {k = b.k, i = i, s = s, inv = not (v.fl & 1) and randf() < .5, v = 0.0, L = J.L, W = J.W, morto = 0.0, preso = false, f = randf_range(.8, 1.1), par = 0.0}
		if c.inv: c.s = maxf(_compr(v.p) - s, 0.0)
		var alvo = _onde(c)
		if alvo == null: continue
		var p: Vector3 = alvo.origin; var d := p.distance_to(jogador.global_position)
		if d < 95 or (d < ds and _a_vista(p)): continue
		var ok := true
		for x in carros: if x.no.position.distance_to(p) < 14 + (x.L + c.L) * .6: ok = false
		if not ok: continue
		var vis := Carro.visual(n, CORES[randi() % CORES.size()], false); var no := RigidBody3D.new(); no.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC; no.freeze = true; no.collision_layer = 8; no.collision_mask = 1 | 2 | 4 | 8; no.add_child(vis.no); no.continuous_cd = true
		no.mass = 7000.0 if c.L > 6 else 1000.0; var cs := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(J.W, J.A - .45, J.L); cs.shape = bx; cs.position.y = .4 + (J.A - .45) * .5; no.add_child(cs); add_child(no)
		c.giro = []
		if vis.has("roda"): for w in Carro.por_rodas(vis, no): c.giro.append(w[4])
		if vis.has("escada"): vis.escada.visible = randf() < .3
		c.wr = J.get("wr", .45); c.no = no; c.vis = vis; no.transform = alvo; no.reset_physics_interpolation(); c.v = minf(_vmax(v) * c.f, vel + 6 if tras else 99.0); carros.append(c); _luz(c); surgiu_min = minf(surgiu_min, d) if _a_vista(p) else surgiu_min
		return
func _sorteio() -> String:
	var r := randi() % 85
	for f in FROTA: r -= f[1]; if r < 0: return f[0]
	return "gol"
static func _compr(P: PackedVector2Array) -> float:
	var l := 0.0
	for j in P.size() - 1: l += P[j].distance_to(P[j + 1])
	return l
func _vmax(v: Dictionary) -> float: return minf([27.0, 23.0, 16.0, 13.0, 10.0, 11.0, 6.0, 6.0][v.cl] * [1.0, .75, .62][v.sf], v.vel / 3.6 * 1.08 if v.vel else 99.0)
func _luz(c: Dictionary, freia := false) -> void: Carro.acender(c.vis, noite * 5.0, 5.0 if freia else .15 + noite * 1.6)
func luzes(n: float) -> void:
	if absf(n - noite) < .1: return
	noite = n; for c in carros: _luz(c)
## Transformacao do carro c no ponto c.s da via (null = passou do fim)
func _onde(c: Dictionary):
	var b = mundo.blocos.get(c.k)
	if not b: return null
	var v: Dictionary = b.vias[c.i]; var Q: PackedVector2Array = v.p; var s: float = c.s; var n := Q.size()
	for j in n - 1:
		var a := Q[n - 1 - j] if c.inv else Q[j]; var e := Q[n - 2 - j] if c.inv else Q[j + 1]; var l := a.distance_to(e)
		if s > l: s -= l; continue
		var d := (e - a) / maxf(l, .01); var lat: float = v.w * ((.25 if v.fl >> 5 != 3 else 1.8 / v.w) if not (v.fl & 1) else (.19 if v.fl >> 5 != 2 else (.55 + 5.32 - v.w * .5) / v.w if c.f < .95 else (.55 + 1.8 - v.w * .5) / v.w) * (1.0 if v.fl >> 5 == 2 or c.f > .95 else -1.0)); var p := a + d * s + Vector2(-d.y, d.x) * lat; var W := Vector2(c.k) * Mundo.CS + p; var y := mundo.altura(W); var y2 := mundo.altura(W + d * 2.0)
		if v.y.size(): var ya: float = v.y[n - 1 - j if c.inv else j]; var yb: float = v.y[n - 2 - j if c.inv else j + 1]; y = lerpf(ya, yb, s / maxf(l, .01)); y2 = y + (yb - ya) / maxf(l, .5) * 2.0
		return Transform3D(Basis.looking_at(Vector3(d.x, (y2 - y) / 2.0, d.y)), mundo.local(W, y + .04))
	return null
func _pos(c: Dictionary) -> bool:
	var b = mundo.blocos.get(c.k)
	if not b: c.preso = true; return false
	var v: Dictionary = b.vias[c.i]; var Q: PackedVector2Array = v.p; var n := Q.size(); var s: float = c.s - _compr(Q); var alvo = _onde(c)
	if alvo != null:
		var no: RigidBody3D = c.no; no.transform = Transform3D(no.transform.basis.orthonormalized().slerp(alvo.basis, .14), Vector3(lerpf(no.position.x, alvo.origin.x, .3), lerpf(no.position.y, alvo.origin.y, .5), lerpf(no.position.z, alvo.origin.z, .3))); return true
	var fim := Vector2(c.k) * Mundo.CS + (Q[0] if c.inv else Q[n - 1]); var op := []; var ant := (Q[0] - Q[1] if c.inv else Q[n - 1] - Q[n - 2]).normalized()
	for t in mundo.ligacoes(fim):
		if t[0] == c.k and t[1] == c.i: continue
		var w: Dictionary = mundo.blocos[t[0]].vias[t[1]]
		if (w.fl & 1 and t[2] == 1) or w.cl == 7: continue
		var R: PackedVector2Array = w.p; var d2 := (R[1] - R[0] if t[2] == 0 else R[R.size() - 2] - R[R.size() - 1]).normalized(); var x := ant.dot(d2)
		if x > -.5: op.append([t, (x + 1) * (3.0 if w.cl == v.cl else 1.0) * (1.0 if w.sf <= v.sf else .3)])
	if op.is_empty():
		c.preso = true; c.v = 0.0; return false # rua sem saida: espera parado ate sair de vista
	var tot := 0.0; for x in op: tot += x[1]
	var r := randf() * tot
	for x in op:
		r -= x[1]
		if r <= 0: c.k = x[0][0]; c.i = x[0][1]; c.inv = x[0][2] == 1; c.s = maxf(s, 0.0); break
	return true
func _andar(c: Dictionary, dt: float, P: Vector3, VJ: Vector3, dj: float) -> void:
	if c.preso: return
	var b = mundo.blocos.get(c.k)
	if not b: c.preso = true; return
	var no: RigidBody3D = c.no; var fr := -no.transform.basis.z; var alvo: float = _vmax(b.vias[c.i]) * c.f; var vis: float = 8.0 + c.v * 1.7 + c.L * .5
	var to := P - no.position; var fd := to.dot(fr); var lado := (to - fr * fd); var alt := absf(lado.y); lado.y = 0; var folga: float = c.W * .5 + 1.0; var livre: float = fd - c.L * .5 - 2.2; var freia := false
	if alt < 2.5:
		if fd > 0 and fd < vis and lado.length() < folga + .5: alvo = minf(alvo, maxf(0, VJ.dot(fr)) * .9 * clampf((livre - 2) / vis, 0, 1))
		perto_min = minf(perto_min, dj)
	for o in carros:
		if o == c: continue
		to = o.no.position - no.position; fd = to.dot(fr)
		if fd > 0 and fd < vis + o.L * .5 and absf(to.y) < 2.5 and (to - fr * fd).length() < 1.7 and (-o.no.transform.basis.z).dot(fr) > -.4: alvo = minf(alvo, o.v * clampf((fd - c.L * .5 - o.L * .5 - 2) / 8, 0, 1))
	c.par = c.par + dt if c.v < .3 else 0.0
	if c.par > 14 and dj > 60: c.preso = true
	freia = alvo < c.v - 1.0; c.v = move_toward(c.v, alvo, dt * (3.0 if alvo > c.v else 11.0)); var passo: float = c.v * dt
	# trava final: nunca avanca para cima do jogador
	if alt < 2.5 and livre > -c.L - 2.2 and livre < passo + .8 and lado.length() < folga and (P - no.position).dot(fr) > 0: c.v = 0.0; passo = 0.0
	if passo > 0.0: c.s += passo; _pos(c)
	for w: Node3D in c.giro: w.rotate_x(-passo / c.wr)
	if freia != c.get("freia", false): c.freia = freia; _luz(c, freia)
	# batida do jogador solta o carro para a fisica
	if dj < 9 + VJ.length() * dt * 3:
		var rel: Vector3 = VJ - fr * c.v; var pr: Vector3 = no.global_transform.affine_inverse() * P
		if rel.length() > 2.5 and absf(pr.y) < 2.5 and absf(pr.x) < (2.4 if c.L > 6 else 1.75) + absf(rel.dot(no.transform.basis.x)) * dt * 2 and absf(pr.z) < c.L * .5 + 2.2 + rel.length() * dt * 2 and rel.dot((no.position - P).normalized()) > 0: no.freeze = false; no.linear_velocity = fr * c.v; c.v = 0.0
