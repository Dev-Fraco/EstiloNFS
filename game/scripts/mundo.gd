class_name Mundo
extends Node3D
## Carrega o mapa real em blocos de 512 m, em segundo plano, com origem flutuante.
const CS := 512.0
const N := 32
const ST := 16.0
const ANG := TAU / 65535.0
enum { ASFALTO, CALCAMENTO, TERRA, FORA, ROCHA, LAMA, AREIA }
var bin: PackedByteArray
var indice := {}            # Vector2i -> [offset, tam, bruto]
var blocos := {}            # Vector2i -> Dictionary com nos e dados
var pedidos := {}           # Vector2i -> task id
var prontos: Array = []
var trava := Mutex.new()
var origem := Vector2i.ZERO # bloco que esta no (0,0,0) do Godot
var raio := 2
var fracao_mato := 1.0
var mapa: Dictionary
var rota: PackedVector2Array
var rota_km: PackedFloat32Array
var malhas := {}
var mats := {}
var nos_pontas := {}        # Vector2i (metro) -> Array de [chave, i, fim]
var longe := {}
var no_longe: MeshInstance3D
var longe_centro := Vector2(1e9, 1e9)
var longe_task := -1
var longe_novo = null
var marcos_piso: Callable   # piso das construcoes unicas (crista da barragem)
var marcos: Array = []      # [no, pos global Vector3 double via arrays]
var corpos: Array = []
var alvo_chave := Vector2i(99999, 99999)
var _col_t := 0.0
var _bicho_t := 0.0
signal origem_mudou(delta: Vector3)

func _ready() -> void:
	bin = FileAccess.get_file_as_bytes("res://data/mundo.bin")
	var n := bin.decode_u32(4)
	var base := 8 + n * 16
	for i in n:
		var o := 8 + i * 16
		indice[Vector2i(bin.decode_s16(o), bin.decode_s16(o + 2))] = [base + bin.decode_u32(o + 4), bin.decode_u32(o + 8), bin.decode_u32(o + 12)]
	mapa = JSON.parse_string(FileAccess.get_file_as_string("res://data/mapa.json"))
	var ac := 0.0
	for p in mapa.rota:
		var v := Vector2(p[0], p[1])
		if rota.size(): ac += rota[rota.size() - 1].distance_to(v)
		rota.append(v); rota_km.append(ac / 1000.0 + mapa.km_ini)
	var f := FileAccess.open("res://data/longe.bin", FileAccess.READ)
	longe = {x = f.get_float(), z = f.get_float(), nx = f.get_32(), nz = f.get_32()}
	longe.h = f.get_buffer(f.get_length() - 16).decompress(longe.nx * longe.nz * 2, FileAccess.COMPRESSION_DEFLATE)
	_materiais()
	_prefabs()
	no_longe = MeshInstance3D.new(); no_longe.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(no_longe)
	for i in 70:
		var b := StaticBody3D.new(); b.collision_layer = 2; b.collision_mask = 0
		var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); b.add_child(c); b.position = Vector3(0, -900 - i * 5, 0); add_child(b); corpos.append(b)
	Marcos.criar(self)

func _tx(n: String) -> Texture2D: return load("res://textures/" + n)
func _mat(sh: String, p: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/%s.gdshader" % sh)
	for k in p: m.set_shader_parameter(k, p[k])
	return m
func _materiais() -> void:
	var gr := {g_cor = _tx("rocha_cor.jpg"), g_nor = _tx("rocha_nor.jpg"), g_mac = _tx("rocha_macro_cor.jpg"), g_rui = _tx("ruido.png")}
	mats.terreno = _mat("terreno", gr.merged({t_sertao = _tx("sertao_cor.jpg"), n_sertao = _tx("sertao_nor.jpg"), t_pedrisco = _tx("pedrisco_cor.jpg"), t_urbano = _tx("concreto_cor.jpg"), t_lama = _tx("lama_cor.jpg"), n_lama = _tx("lama_nor.jpg"), t_areia = _tx("areia_cor.jpg")}))
	var cl: Array = JSON.parse_string(FileAccess.get_file_as_string("res://data/chao_longe.json")); mats.longe = _mat("longe", gr.merged({t_chao = load("res://data/chao_longe.webp"), area = Vector4(cl[0], cl[1], cl[2], cl[3])})); mats.rocha = _mat("rocha", gr)
	for e: Array in [["agua_pedra", 0, "rocha", Color.WHITE], ["seco", 1, "rocha", Color.WHITE], ["capa", 2, "concreto", Color.WHITE], ["torre", 0, "rocha", Color(1.5, 1.4, 1.2)], ["piso", 3, "concreto", Color.WHITE], ["galpao", 4, "rocha", Color.WHITE], ["chale", 10, "rocha", Color.WHITE], ["cantaria", 2, "concreto", Color(1.15, 1.1, 1.05)], ["telha", 5, "telha", Color.WHITE], ["caiado", 6, "reboco", Color(.86, .84, .78)], ["ocre", 6, "reboco", Color(.80, .62, .33)], ["amarelo", 6, "reboco", Color(.96, .74, .17)], ["vermelho", 6, "reboco", Color(.52, .07, .09)], ["terracota", 6, "reboco", Color(.62, .24, .13)], ["madeira_verde", 7, "", Color(.03, .30, .12)], ["madeira", 7, "", Color(.30, .19, .11)], ["madeira_azul", 7, "", Color(.13, .27, .36)], ["azul", 6, "reboco", Color(.10, .28, .55)], ["prata", 8, "", Color(.74, .75, .77)], ["ferro", 8, "", Color(.20, .18, .16)], ["coluna", 8, "", Color(.66, .65, .62)], ["poste", 8, "", Color(.52, .54, .56)], ["lampada", 9, "", Color.WHITE],
		["igreja", 6, "reboco", Color(.90, .87, .80)], ["laranja", 6, "reboco", Color(.74, .455, .125)], ["moldura", 6, "reboco", Color(.47, .245, .11)], ["agulha", 6, "reboco", Color(.58, .345, .27)], ["barrado", 6, "concreto", Color(.50, .49, .42)], ["ocre_velho", 6, "descascado", Color(1.0, .66, .10)], ["cinza", 6, "reboco", Color(.66, .67, .67)], ["escuro", 6, "", Color(.035, .032, .03)], ["porta_ocre", 7, "", Color(.50, .31, .10)], ["vidro", 7, "", Color(.10, .13, .15)], ["veneziana", 11, "", Color(.60, .32, .11)], ["vitral", 12, "", Color.WHITE], ["zinco", 13, "", Color(.80, .81, .80)], ["degrau", 14, "concreto", Color(1.0, .97, .92)], ["adro", 14, "concreto", Color(1.25, 1.2, 1.14)], ["relva", 14, "sertao", Color(.62, .78, .34)], ["tijolao", 15, "", Color(.29, .155, .125)], ["tronco", 6, "concreto", Color(.55, .53, .49)], ["folha", 8, "", Color(.10, .24, .05)]]:
		var pr := {tipo = e[1], cor = e[3]}
		if e[2] != "": pr.tex = _tx(e[2] + "_cor.jpg"); pr.nor = _tx(e[2] + "_nor.jpg")
		if e[0] in ["igreja", "laranja", "moldura", "agulha"]: pr.sujo = .35
		mats["c_" + e[0]] = _mat("cedro", pr)
	mats.c_grade = _mat("gradil", {tex = _tx("gradil.png")}); mats.c_corrente = _mat("corrente", {}); mats.c_agua = _mat("agua", {ondas = _tx("ondas_nor.png")}); mats.c_pedra = mats.rocha; mats.c_pedrao = _mat("rocha", gr.merged({pedrao = 1.0}))
	var con := StandardMaterial3D.new(); con.albedo_texture = _tx("concreto_cor.jpg"); con.normal_enabled = true; con.normal_texture = _tx("concreto_nor.jpg"); con.uv1_triplanar = true; con.uv1_scale = Vector3(.28, .28, .28); con.albedo_color = Color(1.05, 1.0, .94); con.roughness = .9; con.cull_mode = BaseMaterial3D.CULL_DISABLED; mats.concreto = con
	mats.capim = _mat("capim", {folhas = _tx("folhas.png")})
	var fio := StandardMaterial3D.new(); fio.albedo_color = Color(.02, .02, .02); fio.cull_mode = BaseMaterial3D.CULL_DISABLED; fio.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; mats.fio = fio
	mats.pista = [
		_mat("pista", {tex = _tx("asfalto_cor.jpg"), nor = _tx("asfalto_nor.jpg"), tipo = 0, camada = 3.0}),
		_mat("pista", {tex = _tx("calcamento_cor.jpg"), nor = _tx("calcamento_nor.jpg"), tipo = 1, camada = 2.0}),
		_mat("pista", {tex = _tx("terra_cor.jpg"), nor = _tx("terra_nor.jpg"), tipo = 2, camada = 1.0}),
		_mat("pista", {tex = _tx("concreto_cor.jpg"), nor = _tx("concreto_nor.jpg"), tipo = 3, camada = 0.0})]
	for i in 7: mats["casa%d" % i] = _mat("casa", {reboco = _tx("reboco_cor.jpg"), reboco_n = _tx("reboco_nor.jpg"), descasca = _tx("descascado_cor.jpg"), tijolo = _tx("tijolo_cor.jpg"), tijolo_n = _tx("tijolo_nor.jpg"), telha = _tx("telha_cor.jpg"), telha_n = _tx("telha_nor.jpg"), fach = _tx("fachada_cor.png"), fach_n = _tx("fachada_nor.png"), tipo = i % 6})
	mats.planta = _mat("planta", {folhas = _tx("folhas.png"), vento = 1.0, copa = 3.35})
	mats.mata = _mat("planta", {folhas = _tx("folhas.png"), vento = .6, copa = 5.0})
	mats.fixo = _mat("planta", {folhas = _tx("folhas.png")})
	for e: Array in [["boi", Vector3(1.0, .66, .8)], ["bode", Vector3(.6, .34, 1.35)], ["cavalo", Vector3(1.25, .70, 1.2)]]: mats[e[0]] = _mat("planta", {folhas = _tx("folhas.png"), bicho = 1.0, ombro = e[1]})
	mats.luz = _mat("luz_chao", {})

func _prefabs() -> void:
	for i in 7: malhas["casa%d" % i] = [_casa(i, true), _casa(i, false)]
	for n in ["carnauba", "catingueira", "mandacaru", "juazeiro", "coqueiro", "moita", "mata", "mata_longe", "cerca", "poste", "boi", "bode", "cavalo"]:
		if n == "poste": malhas[n] = _malha_poste(); continue
		malhas[n] = _malha_glb(n, mats[n] if n in ["boi", "bode", "cavalo"] else mats.fixo if n in ["cerca", "poste", "mandacaru"] else mats.mata if n.begins_with("mata") else mats.planta)
	# sombra da mata: so um volume opaco simples (a folha recortada na sombra custava 2/3 do quadro)
	var es := SphereMesh.new(); es.radial_segments = 18; es.rings = 4; es.radius = 1.0; es.height = 2.0; var ae := es.get_mesh_arrays(); var ve: PackedVector3Array = ae[Mesh.ARRAY_VERTEX]
	for i in ve.size(): var ac := atan2(ve[i].z, ve[i].x); ve[i] = ve[i] * Vector3(3.3, 2.4, 3.3) * (1.0 + .16 * sin(ac * 3.0 + ve[i].y * 2.0) + .13 * sin(ac * 7.0 + 1.0)) + Vector3(0, 4.7, 0)
	ae[Mesh.ARRAY_VERTEX] = ve; var se := ArrayMesh.new(); se.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ae); se.surface_set_material(0, StandardMaterial3D.new()); malhas.mata_sombra = se
	var q := PlaneMesh.new(); q.size = Vector2(26, 26); q.material = mats.luz; malhas.luz = q

func _malha_glb(n: String, m: Material) -> Mesh:
	var c: Node = load("res://models/%s.glb" % n).instantiate()
	var mi: MeshInstance3D = c.find_children("*", "MeshInstance3D", true, false)[0]
	var r: Mesh = mi.mesh.duplicate()
	for s in r.get_surface_count(): r.surface_set_material(s, m)
	c.free(); return r

## Casa unitaria: x,z em [-.5,.5], y em [0,1] + deslocamento em metros no CUSTOM0
func _casa(t: int, det: bool) -> ArrayMesh:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); st.set_custom_format(0, SurfaceTool.CUSTOM_RGBA_FLOAT)
	var tri := func(p: Array, o: Array, nn: Vector3, parte: int) -> void:
		for i in 3: st.set_normal(nn); st.set_uv2(Vector2(parte, 0)); st.set_custom(0, o[i]); st.add_vertex(p[i])
	# quad com vertices em ordem anti-horaria vista de fora
	var quad := func(p: Array, o: Array, nn: Vector3, parte: int) -> void:
		tri.call([p[0], p[2], p[1]], [o[0], o[2], o[1]], nn, parte); tri.call([p[0], p[3], p[2]], [o[0], o[3], o[2]], nn, parte)
	# caixa de a (unit)+oa (m) ate b+ob
	var caixa := func(a: Vector3, oa: Vector3, b: Vector3, ob: Vector3, parte: int, faces := "xXzZY") -> void:
		var v := func(i: int, j: int, k: int) -> Array:
			return [Vector3(b.x if i else a.x, b.y if j else a.y, b.z if k else a.z), Color(ob.x if i else oa.x, ob.y if j else oa.y, ob.z if k else oa.z, 0)]
		var F := {"Z": [[0,0,1],[1,0,1],[1,1,1],[0,1,1],Vector3.BACK], "z": [[1,0,0],[0,0,0],[0,1,0],[1,1,0],Vector3.FORWARD], "X": [[1,0,1],[1,0,0],[1,1,0],[1,1,1],Vector3.RIGHT], "x": [[0,0,0],[0,0,1],[0,1,1],[0,1,0],Vector3.LEFT], "Y": [[0,1,1],[1,1,1],[1,1,0],[0,1,0],Vector3.UP], "y": [[0,0,0],[1,0,0],[1,0,1],[0,0,1],Vector3.DOWN]}
		for f in faces:
			var P := []; var O := []
			for q in 4: var r: Array = v.call(F[f][q][0], F[f][q][1], F[f][q][2]); P.append(r[0]); O.append(r[1])
			quad.call(P, O, F[f][4], parte)
	var A := Vector3(-.5, 0, -.5); var B := Vector3(.5, 1, .5); var Z3 := Vector3.ZERO
	caixa.call(A, Vector3(0, -1.6, 0), B, Z3, 0, "xXzZ" if t in [1, 2, 4] else "xXzZY")
	if t in [1, 2, 4]: # duas aguas, cumeeira paralela a rua
		var k := .17 if t != 4 else .08; var pt := 1 if t != 4 else 5; var e := .45 if t != 4 else .15; var ny := Vector3(0, 1, k * 2).normalized(); var nz := Vector3(0, 1, -k * 2).normalized()
		quad.call([Vector3(-.5, 1, .5), Vector3(.5, 1, .5), Vector3(.5, 1, 0), Vector3(-.5, 1, 0)], [Color(-e, -e * k * 2, e, 0), Color(e, -e * k * 2, e, 0), Color(e, 0, 0, k), Color(-e, 0, 0, k)], ny, pt)
		quad.call([Vector3(.5, 1, -.5), Vector3(-.5, 1, -.5), Vector3(-.5, 1, 0), Vector3(.5, 1, 0)], [Color(e, -e * k * 2, -e, 0), Color(-e, -e * k * 2, -e, 0), Color(-e, 0, 0, k), Color(e, 0, 0, k)], nz, pt)
		tri.call([Vector3(.5, 1, .5), Vector3(.5, 1, 0), Vector3(.5, 1, -.5)], [Color(0, 0, 0, 0), Color(0, 0, 0, k), Color(0, 0, 0, 0)], Vector3.RIGHT, 0)
		tri.call([Vector3(-.5, 1, -.5), Vector3(-.5, 1, 0), Vector3(-.5, 1, .5)], [Color(0, 0, 0, 0), Color(0, 0, 0, k), Color(0, 0, 0, 0)], Vector3.LEFT, 0)
	if t == 2: # alpendre
		quad.call([Vector3(-.5, 1, .5), Vector3(.5, 1, .5), Vector3(.5, 1, .5), Vector3(-.5, 1, .5)], [Color(-.45, -.75, 2.6, 0), Color(.45, -.75, 2.6, 0), Color(.45, -.1, .1, 0), Color(-.45, -.1, .1, 0)], Vector3(0, 1, .28).normalized(), 1)
		if det:
			for x: float in [-.5, -.17, .17, .5]: caixa.call(Vector3(x, 0, .5), Vector3(-.09, -1, 2.2), Vector3(x, 1, .5), Vector3(.09, -.7, 2.38), 6, "xXzZ")
			caixa.call(Vector3(-.5, 0, .5), Vector3(0, -1.6, 0), Vector3(.5, 0, .5), Vector3(0, .18, 2.5), 2)
	if det and t <= 1: caixa.call(Vector3(-.5, 0, .5), Vector3(0, -1.6, 0), Vector3(.5, 0, .5), Vector3(0, .10, .95), 2)
	if t == 0 or t == 3: # platibanda com moldura
		caixa.call(Vector3(-.5, 1, .5), Vector3(0, 0, -.18), Vector3(.5, 1, .5), Vector3(0, .75, .02), 0 if t == 0 else 2)
		if det:
			caixa.call(Vector3(-.5, 1, .5), Vector3(0, .75, -.24), Vector3(.5, 1, .5), Vector3(0, .88, .12), 2, "xXzZYy"); caixa.call(Vector3(-.5, 1, .5), Vector3(0, -.12, 0), Vector3(.5, 1, .5), Vector3(0, .0, .08), 2, "xXZYy")
			if t == 0: caixa.call(Vector3(-.18, 1, .5), Vector3(0, .85, -.2), Vector3(.18, 1, .5), Vector3(0, 1.25, .06), 2)
			caixa.call(Vector3(.2, 1, -.2), Vector3(-.6, 0, -.6), Vector3(.2, 1, -.2), Vector3(.6, 1.0, .6), 2 if t == 0 else 5)
	if t == 3: # marquise e letreiro
		caixa.call(Vector3(-.5, 0, .5), Vector3(0, 2.72, 0), Vector3(.5, 0, .5), Vector3(0, 2.86, 1.25), 2, "xXZYy")
		caixa.call(Vector3(-.46, 0, .5), Vector3(0, 2.95, 0), Vector3(.46, 0, .5), Vector3(0, 3.9, .16), 4, "xXZYy")
	if t == 4: caixa.call(Vector3(-.5, 1, .5), Vector3(0, 0, -.15), Vector3(.5, 1, .5), Vector3(0, .6, .05), 2)
	if t == 5:
		caixa.call(Vector3(0, 1, 0), Vector3(-2.5, 0, -2.5), Vector3(0, 1, 0), Vector3(2.5, 3.2, 2.5), 2)
		if det: caixa.call(Vector3(-.5, 0, .5), Vector3(-.3, 2.75, 0), Vector3(.5, 0, .5), Vector3(.3, 3.05, 1.6), 2, "xXZYy"); caixa.call(Vector3(-.5, 1, .5), Vector3(-.15, 0, -.3), Vector3(.5, 1, .5), Vector3(.15, 1.1, .15), 2)
	var m := st.commit(); m.surface_set_material(0, mats["casa%d" % t]); return m

# ------------------------------------------------------------------ alturas
static func h_bloco(H: PackedFloat32Array, x: float, z: float) -> float:
	var fx := clampf(x / ST, 0, N - .0001); var fz := clampf(z / ST, 0, N - .0001); var i := int(fx); var j := int(fz); fx -= i; fz -= j
	var o := j * (N + 1) + i; var a := H[o]; var b := H[o + 1]; var c := H[o + N + 1]; var d := H[o + N + 2]
	return a + (b - a) * fx + (c - a) * fz if fx + fz <= 1.0 else d + (c - d) * (1.0 - fx) + (b - d) * (1.0 - fz)
func global2d(p: Vector3) -> Vector2: return Vector2(p.x + origem.x * CS, p.z + origem.y * CS)
func local(g: Vector2, y := 0.0) -> Vector3: return Vector3(g.x - origem.x * CS, y, g.y - origem.y * CS)
static func chave(g: Vector2) -> Vector2i: return Vector2i(floori(g.x / CS), floori(g.y / CS))
func altura(g: Vector2) -> float:
	var k := chave(g); var b = blocos.get(k)
	if b: return h_bloco(b.H, g.x - k.x * CS, g.y - k.y * CS)
	return h_longe(g.x, g.y)
func h_longe(x: float, z: float) -> float:
	var fx := clampf((x - longe.x) / 90.0, 0, longe.nx - 1.01); var fz := clampf((z - longe.z) / 90.0, 0, longe.nz - 1.01); var i := int(fx); var j := int(fz); fx -= i; fz -= j
	var H: PackedByteArray = longe.h; var nx: int = longe.nx; var o := (j * nx + i) * 2
	return lerpf(lerpf(H.decode_u16(o), H.decode_u16(o + 2), fx), lerpf(H.decode_u16(o + nx * 2), H.decode_u16(o + nx * 2 + 2), fx), fz) / 50.0 - 20.0

## Tipo de piso, classe da via, urbano? no ponto global
func piso(g: Vector2, y := INF) -> Dictionary:
	var k := chave(g); var b = blocos.get(k); var r := {tipo = FORA, via = -1, urbano = false, dist = 99.0, vel = 0}
	if not b: return r
	var p := g - Vector2(k) * CS; var melhor := 99.0
	for i in b.vias.size():
		var v: Dictionary = b.vias[i]
		if not v.caixa.has_point(p): continue
		var P: PackedVector2Array = v.p
		for j in P.size() - 1:
			var d: float = p.distance_to(Geometry2D.get_closest_point_to_segment(p, P[j], P[j + 1])) - v.w * .5
			if b.alto and d < 3.0 and y < 1e8 and absf(_y_seg(v, j, Geometry2D.get_closest_point_to_segment(p, P[j], P[j + 1]), b.H) - y) > 3.0: continue
			var dentro: bool = d < 0.0 and melhor < 0.0 # sobrepostas: vale a que e desenhada por cima
			if (v.sf < r.tipo or (v.sf == r.tipo and d < melhor)) if dentro else d < melhor: melhor = d; r.tipo = v.sf; r.via = v.cl; r.urbano = v.fl & 4 != 0; r.vel = v.vel
	r.dist = melhor
	if melhor > .7:
		var o := clampi(roundi(p.y / ST), 0, N) * (N + 1) + clampi(roundi(p.x / ST), 0, N); var c: Color = b.cores[o]
		r.tipo = LAMA if c.b > .5 else ROCHA if c.g > .5 else AREIA if c.a > .5 else FORA; r.via = -1
	if r.tipo == FORA and marcos_piso.is_valid() and marcos_piso.call(g, y): r.tipo = CALCAMENTO
	return r

# ------------------------------------------------------------------ streaming
func atualizar(g: Vector2, urgente := false, vel := Vector2.ZERO) -> void:
	var c := chave(g); var rapido := vel.length() > 45.0; var fr := vel.normalized()
	if c != alvo_chave:
		alvo_chave = c
		for k in blocos.keys():
			if maxi(absi(k.x - c.x), absi(k.y - c.y)) > raio + (4 if rapido and (Vector2(k - c)).dot(fr) > 0 else 1): _soltar(k)
			else: _detalhe(k)
	var falta := []
	for dx in range(-raio, raio + 1):
		for dz in range(-raio, raio + 1):
			var k := c + Vector2i(dx, dz)
			if indice.has(k) and not blocos.has(k) and not pedidos.has(k): falta.append(k)
	if rapido: # muito rapido: pede tambem a faixa da frente, ate 6 s adiante
		for t in range(1, 5):
			var a := chave(g + vel * minf(t * 1.5, 1500.0 / vel.length()))
			for dx in range(-1, 2):
				for dz in range(-1, 2):
					var k := a + Vector2i(dx, dz)
					if indice.has(k) and not blocos.has(k) and not pedidos.has(k) and not falta.has(k): falta.append(k)
		var gg := g + vel * 1.2; falta.sort_custom(func(a, b): return (Vector2(a) + Vector2(.5, .5)).distance_squared_to(gg / CS) < (Vector2(b) + Vector2(.5, .5)).distance_squared_to(gg / CS))
	else: falta.sort_custom(func(a, b): return (Vector2(a) + Vector2(.5, .5)).distance_squared_to(g / CS) < (Vector2(b) + Vector2(.5, .5)).distance_squared_to(g / CS))
	while falta.size() and pedidos.size() < (8 if urgente else 4 if rapido else 3):
		var k: Vector2i = falta.pop_front(); pedidos[k] = WorkerThreadPool.add_task(_montar.bind(k))
	for vez in (6 if urgente else 2 if rapido else 1):
		trava.lock(); var r = prontos.pop_front() if prontos.size() else null; trava.unlock()
		if not r: break
		WorkerThreadPool.wait_for_task_completion(pedidos[r.k]); pedidos.erase(r.k)
		if maxi(absi(r.k.x - c.x), absi(r.k.y - c.y)) <= raio + (4 if rapido else 1): _instalar(r)
	_longe(g)
	if capim_raio > 0: _capim(g)

func pronto_em(g: Vector2) -> bool:
	var c := chave(g)
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			if indice.has(c + Vector2i(dx, dz)) and not blocos.has(c + Vector2i(dx, dz)): return false
	return true
func tudo_pronto() -> bool:
	for dx in range(-raio, raio + 1):
		for dz in range(-raio, raio + 1):
			if indice.has(alvo_chave + Vector2i(dx, dz)) and not blocos.has(alvo_chave + Vector2i(dx, dz)): return false
	return longe_task < 0 and no_longe.mesh != null and (capim_raio == 0 or (capim_ped.is_empty() and capim.size() > 4))

func recentrar(g: Vector2) -> void:
	var c := chave(g)
	if maxi(absi(c.x - origem.x), absi(c.y - origem.y)) < 5: return
	var d := Vector3(origem.x - c.x, 0, origem.y - c.y) * CS; origem = c
	for k in blocos: blocos[k].no.position = Vector3(k.x - origem.x, 0, k.y - origem.y) * CS; blocos[k].no.reset_physics_interpolation()
	for m in marcos: m[0].position = local(m[1], m[2]); m[0].reset_physics_interpolation()
	if no_longe.mesh: no_longe.position = local(longe_centro); no_longe.reset_physics_interpolation()
	for b in corpos: b.position.y = -900
	for k in capim: capim[k].position = local(Vector2(k) * CC); capim[k].reset_physics_interpolation()
	_ret(); origem_mudou.emit(d)

func _ret() -> void:
	var a := local(Vector2(alvo_chave - Vector2i(raio, raio)) * CS); var b := local(Vector2(alvo_chave + Vector2i(raio + 1, raio + 1)) * CS)
	# so recorta o relevo distante onde os blocos ja chegaram
	var x0 := alvo_chave.x; var x1 := x0; var z0 := alvo_chave.y; var z1 := z0; var ok := true
	var cheio := func(i0: int, j0: int, i1: int, j1: int) -> bool:
		for i in range(i0, i1 + 1):
			for j in range(j0, j1 + 1):
				if not blocos.has(Vector2i(i, j)): return false
		return true
	while ok:
		ok = false
		if x0 > alvo_chave.x - raio and cheio.call(x0 - 1, z0, x0 - 1, z1): x0 -= 1; ok = true
		if x1 < alvo_chave.x + raio and cheio.call(x1 + 1, z0, x1 + 1, z1): x1 += 1; ok = true
		if z0 > alvo_chave.y - raio and cheio.call(x0, z0 - 1, x1, z0 - 1): z0 -= 1; ok = true
		if z1 < alvo_chave.y + raio and cheio.call(x0, z1 + 1, x1, z1 + 1): z1 += 1; ok = true
	if not blocos.has(alvo_chave): RenderingServer.global_shader_parameter_set("perto_ret", Vector4.ZERO); return
	a = local(Vector2(x0, z0) * CS); b = local(Vector2(x1 + 1, z1 + 1) * CS)
	RenderingServer.global_shader_parameter_set("perto_ret", Vector4(a.x + 40, a.z + 40, b.x - 40, b.z - 40))

func _soltar(k: Vector2i) -> void:
	for v in blocos[k].vias:
		for e in 2: 
			var q := _ponta(Vector2(k) * CS + v.p[0 if e == 0 else v.p.size() - 1])
			if nos_pontas.has(q):
				nos_pontas[q] = nos_pontas[q].filter(func(t): return t[0] != k)
				if nos_pontas[q].is_empty(): nos_pontas.erase(q)
	blocos[k].no.queue_free(); blocos.erase(k)
static func _ponta(g: Vector2) -> Vector2i: return Vector2i(roundi(g.x), roundi(g.y))
func ligacoes(g: Vector2) -> Array:
	var r := []; var q := _ponta(g)
	for dx in range(-1, 2):
		for dz in range(-1, 2): r.append_array(nos_pontas.get(q + Vector2i(dx, dz), []))
	return r

func _detalhe(k: Vector2i) -> void:
	var d := maxi(absi(k.x - alvo_chave.x), absi(k.y - alvo_chave.y)); var b: Dictionary = blocos[k]
	for m in b.casas: m[0].mesh = malhas[m[1]][0 if d <= 1 else 1]
	for n in b.finos: n.visible = d <= 1
	for n in b.sombra: n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if d <= 1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if d <= 1 and not b.has("corpo"):
		var s := ConcavePolygonShape3D.new(); s.set_faces(b.faces); s.backface_collision = true; var c := CollisionShape3D.new(); c.shape = s; var sb := StaticBody3D.new(); sb.collision_layer = 1; sb.collision_mask = 0; sb.add_child(c); b.no.add_child(sb); b.corpo = sb
	elif d > 1 and b.has("corpo"): b.corpo.queue_free(); b.erase("corpo")

func _instalar(r: Dictionary) -> void:
	var no := Node3D.new(); no.position = Vector3(r.k.x - origem.x, 0, r.k.y - origem.y) * CS; r.no = no; r.finos = []; r.sombra = []
	var t := MeshInstance3D.new(); t.mesh = r.malha; no.add_child(t); var mt: ShaderMaterial = mats.terreno.duplicate(); mt.set_shader_parameter("t_chao", ImageTexture.create_from_image(r.chao)); t.material_override = mt; r.erase("chao")
	t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if r.pistas:
		var p := MeshInstance3D.new(); p.mesh = r.pistas; p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; no.add_child(p)
	if r.obra: var ob := MeshInstance3D.new(); ob.mesh = r.obra; no.add_child(ob); r.sombra.append(ob)
	if r.fios: var fi := MeshInstance3D.new(); fi.mesh = r.fios; fi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; no.add_child(fi); r.finos.append(fi)
	var casas := []
	for e in r.mms:
		var mi := MultiMeshInstance3D.new(); mi.multimesh = e.mm; mi.custom_aabb = r.caixa; no.add_child(mi)
		if e.nome.begins_with("casa"): casas.append([e.mm, e.nome]); r.sombra.append(mi)
		elif e.nome in ["cerca", "moita", "boi", "bode", "cavalo"]: r.finos.append(mi); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if e.nome in ["boi", "bode", "cavalo"] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif e.nome == "luz": mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else: r.sombra.append(mi)
	for e: Array in r.mata:
		for i in 3:
			var mi := MultiMeshInstance3D.new(); mi.multimesh = e[2 + i]; mi.position = e[0]; mi.custom_aabb = e[1]; no.add_child(mi)
			if i == 0: mi.visibility_range_end = 190; mi.visibility_range_end_margin = 12; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			elif i == 2: mi.visibility_range_end = 230; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			else: mi.visibility_range_begin = 190; mi.visibility_range_begin_margin = 12; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	r.casas = casas; blocos[r.k] = r; add_child(no)
	for i in r.vias.size():
		var P: PackedVector2Array = r.vias[i].p
		for e in 2:
			var q := _ponta(Vector2(r.k) * CS + P[0 if e == 0 else P.size() - 1])
			if not nos_pontas.has(q): nos_pontas[q] = []
			nos_pontas[q].append([r.k, i, e])
	_detalhe(r.k); _ret()

# ------------------------------------------------------------------ montagem (fora da thread principal)
func _montar(k: Vector2i) -> void:
	var e: Array = indice[k]; var d := bin.slice(e[0], e[0] + e[1]).decompress(e[2], FileAccess.COMPRESSION_DEFLATE)
	var nb := d.decode_u16(0); var nr := d.decode_u16(2); var nt := d.decode_u16(4); var nf := d.decode_u16(6); var na := d.decode_u16(8); var nl := d.decode_u16(10)
	var o := 12; var M := N + 1; var H := PackedFloat32Array(); H.resize(M * M); var hmin := 1e9; var hmax := -1e9
	for i in M * M: H[i] = d.decode_u16(o + i * 2) / 50.0 - 20.0; hmin = minf(hmin, H[i]); hmax = maxf(hmax, H[i])
	o += M * M * 2
	var V := PackedVector3Array(); var NN := PackedVector3Array(); var C := PackedColorArray(); var U := PackedVector2Array(); V.resize(M * M); NN.resize(M * M); C.resize(M * M); U.resize(M * M)
	for j in M:
		for i in M:
			var q := j * M + i; V[q] = Vector3(i * ST, H[q], j * ST)
			var x0 := H[q - 1] if i > 0 else H[q] * 2 - H[q + 1]; var x1 := H[q + 1] if i < N else H[q] * 2 - H[q - 1]; var z0 := H[q - M] if j > 0 else H[q] * 2 - H[q + M]; var z1 := H[q + M] if j < N else H[q] * 2 - H[q - M]
			NN[q] = Vector3(x0 - x1, 2 * ST, z0 - z1).normalized(); var m := o + q * 5
			C[q] = Color(d[m] / 255.0, d[m + 1] / 255.0, d[m + 2] / 255.0, d[m + 3] / 255.0); U[q] = Vector2(d[m + 4] / 255.0, 0)
	o += M * M * 5
	var I := PackedInt32Array(); var F := PackedVector3Array(); I.resize(N * N * 6); F.resize(N * N * 6); var w := 0
	for j in N:
		for i in N:
			var a := j * M + i
			for q: int in [a, a + 1, a + M, a + 1, a + M + 1, a + M]: I[w] = q; F[w] = V[q]; w += 1
	var ar := []; ar.resize(Mesh.ARRAY_MAX); ar[Mesh.ARRAY_VERTEX] = V; ar[Mesh.ARRAY_NORMAL] = NN; ar[Mesh.ARRAY_COLOR] = C; ar[Mesh.ARRAY_TEX_UV2] = U; ar[Mesh.ARRAY_INDEX] = I
	var malha := ArrayMesh.new(); malha.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar); malha.surface_set_material(0, mats.terreno)
	var r := {k = k, H = H, malha = malha, faces = F, cores = C, mms = [], caixa = AABB(Vector3(-10, hmin - 5, -10), Vector3(CS + 20, hmax - hmin + 110, CS + 20))}
	var sc := CS / 65535.0
	# construcoes
	var lst := [[], [], [], [], [], [], []]; var cx := PackedFloat32Array(); cx.resize(nb * 7)
	for i in nb:
		var p := o + i * 16; var x := d.decode_u16(p) * sc; var z := d.decode_u16(p + 2) * sc; var a := d.decode_u16(p + 4) * ANG; var lw := d.decode_u16(p + 6) * .01; var dp := d.decode_u16(p + 8) * .01; var ht := d.decode_u16(p + 10) * .01; var ts := d.decode_u16(p + 12); var q5 := d.decode_u16(p + 14); var ty := ts & 7; var fundo := ts & 8 != 0; var tl := Color((q5 >> 11) / 31.0, ((q5 >> 5) & 63) / 63.0, (q5 & 31) / 31.0).srgb_to_linear()
		if fundo and ty in [0, 2, 3]: ty = 6 # anexo ou casa de fundos: sem platibanda nem letreiro
		var s := sin(a); var c := cos(a); var y := 1e9
		for sx: float in [-.5, .5]:
			for sz: float in [-.5, .5]: y = minf(y, h_bloco(H, x + c * sx * lw + s * sz * dp, z - s * sx * lw + c * sz * dp))
		y = maxf(y, h_bloco(H, x, z) - 1.2) + .05
		lst[ty].append_array([c, 0.0, s, x, 0.0, 1.0, 0.0, y, -s, 0.0, c, z, tl.r, tl.g, tl.b, 0.0 if fundo else 1.0, lw, dp, ht, (ts >> 8) + .5])
		var q := i * 7; cx[q] = x; cx[q + 1] = z; cx[q + 2] = a; cx[q + 3] = lw; cx[q + 4] = dp; cx[q + 5] = ht; cx[q + 6] = y
	o += nb * 16; r.caixas = cx
	for t in 7: _mm(r, "casa%d" % t, malhas["casa%d" % t][1], lst[t], true)
	# vegetacao
	var NT := ["carnauba", "catingueira", "mandacaru", "juazeiro", "coqueiro", "moita", "mata"]; var lt := [[], [], [], [], [], [], []]; var duros := PackedVector2Array()
	for i in nt:
		var p := o + i * 6; var ts := d.decode_u16(p + 4); var t := ts & 255; var sd := (ts >> 8) / 255.0; var grande := t == 7
		if grande: t = 3 # arvores altas que fecham o tunel da estrada do Cedro
		if fracao_mato < 1.0 and fmod(sd * 97.0, 1.0) > (fracao_mato if t != 6 else .6 if fracao_mato < .5 else 1.0): continue
		var x := d.decode_u16(p) * sc; var z := d.decode_u16(p + 2) * sc; var a := sd * 40.0; var e2 := (.75 + .55 * fmod(sd * 13.7, 1.0)) * (1.5 if t == 5 else 1.7 if grande else 1.0); var c := cos(a) * e2; var s := sin(a) * e2; var g := .8 + .4 * fmod(sd * 7.3, 1.0); var gr := g * (.92 + .16 * fmod(sd * 31.0, 1.0)); var ga := g
		if t == 6: var tom := fmod(sd * 31.0, 1.0); e2 *= .92 + .35 * fmod(sd * 5.1, 1.0); c = cos(a) * e2; s = sin(a) * e2; g = .62 + .75 * tom; gr = .70 + .45 * tom; ga = .75 + .35 * fmod(sd * 3.7, 1.0)
		if t == 3: g *= 1.16; gr *= 1.12 # nim e algaroba: verde claro, puxando para o amarelo
		lt[t].append_array([c, 0.0, s, x, 0.0, e2, 0.0, h_bloco(H, x, z) - .08, -s, 0.0, c, z, g, gr, ga, sd])
		if t != 5: duros.append(Vector2(x, z))
	o += nt * 6; r.duros = duros
	for t in 6: _mm(r, NT[t], malhas[NT[t]], lt[t])
	# mata em quadras de 128 m: perto a arvore cheia com sombra, longe a simplificada
	r.mata = []; var qd := {}; var L6: Array = lt[6]
	for i in L6.size() / 16: var q := Vector2i(int(L6[i * 16 + 3] / 128.0), int(L6[i * 16 + 11] / 128.0)); if not qd.has(q): qd[q] = []
	for i in L6.size() / 16: qd[Vector2i(int(L6[i * 16 + 3] / 128.0), int(L6[i * 16 + 11] / 128.0))].append_array(L6.slice(i * 16, i * 16 + 16))
	for q: Vector2i in qd:
		var y0 := 1e9; var y1 := -1e9; var l: Array = qd[q]
		for i in range(7, l.size(), 16): y0 = minf(y0, l[i]); y1 = maxf(y1, l[i])
		var cen := Vector3(q.x * 128 + 64, (y0 + y1) * .5, q.y * 128 + 64)
		for i in range(0, l.size(), 16): l[i + 3] -= cen.x; l[i + 7] -= cen.y; l[i + 11] -= cen.z
		var tmp := {mms = []}; _mm(tmp, "mata", malhas.mata, l); _mm(tmp, "mata", malhas.mata_longe, l); _mm(tmp, "mata", malhas.mata_sombra, l); r.mata.append([cen, AABB(Vector3(-69, y0 - cen.y - 2, -69), Vector3(138, y1 - y0 + 14, 138)), tmp.mms[0].mm, tmp.mms[1].mm, tmp.mms[2].mm])
	var ce := []
	for i in nf:
		var p := o + i * 8; var x := d.decode_u16(p) * sc; var z := d.decode_u16(p + 2) * sc; var a := d.decode_u16(p + 4) * ANG; var e2 := d.decode_u16(p + 6) * .01 / 4.0; var s := sin(a); var c := cos(a)
		var y0 := h_bloco(H, x - s * 2, z - c * 2); var y1 := h_bloco(H, x + s * 2, z + c * 2)
		ce.append_array([c, 0.0, s * e2, x, 0.0, 1.0, (y1 - y0) / 4.0 * e2, (y0 + y1) * .5, -s, 0.0, c * e2, z, 1.0, 1.0, 1.0, 0.0])
	o += nf * 8; _mm(r, "cerca", malhas.cerca, ce)
	var bi := [[], [], []]; var pal := [[Color(.86, .83, .78), Color(.52, .30, .17), Color(.22, .17, .14), Color(.80, .72, .60)], [Color(.85, .82, .76), Color(.55, .38, .24), Color(.25, .2, .17), Color(.7, .6, .48)], [Color(.42, .22, .11), Color(.28, .15, .09), Color(.62, .55, .48), Color(.5, .3, .14)]]
	for i in na:
		var p := o + i * 8; var x := d.decode_u16(p) * sc; var z := d.decode_u16(p + 2) * sc; var a := d.decode_u16(p + 4) * ANG; var ts := d.decode_u16(p + 6); var t := ts & 255; var sd := ts >> 8; var s := sin(a); var c := cos(a); var g: Color = pal[t][sd & 3].srgb_to_linear()
		bi[t].append_array([c, 0.0, s, x, 0.0, 1.0, 0.0, h_bloco(H, x, z), -s, 0.0, c, z, g.r, g.g, g.b, sd / 255.0])
	o += na * 8
	for t in 3: _mm(r, ["boi", "bode", "cavalo"][t], malhas[["boi", "bode", "cavalo"][t]], bi[t])
	var po := []; var lu := []; var topo := PackedVector3Array(); r.postes = PackedVector3Array()
	for i in nl:
		var p := o + i * 6; var x := d.decode_u16(p) * sc; var z := d.decode_u16(p + 2) * sc; var a := d.decode_u16(p + 4) * ANG; var y := h_bloco(H, x, z); var s := sin(a); var c := cos(a)
		# o braco do poste (+y no Blender) vira -z no Godot: gira 180
		po.append_array([-c, 0.0, -s, x, 0.0, 1.0, 0.0, y, s, 0.0, -c, z, 1.0, 1.0, 1.0, 0.0]); lu.append_array([1.0, 0.0, 0.0, x + s * 3, 0.0, 1.0, 0.0, h_bloco(H, clampf(x + s * 3, 0, CS), clampf(z + c * 3, 0, CS)) + .12, 0.0, 0.0, 1.0, z + c * 3, 1.0, 1.0, 1.0, 0.0])
		duros.append(Vector2(x, z)); r.postes.append(Vector3(x + s * 1.7, y + 7.2, z + c * 1.7)); topo.append(Vector3(x, y + 8.75, z))
	r.duros = duros; r.fios = _fios(topo)
	o += nl * 6; _mm(r, "poste", malhas.poste, po); _mm(r, "luz", malhas.luz, lu)
	# ruas
	var S := [_novo(), _novo(), _novo(), _novo()]; r.vias = []
	for i in nr:
		var v := {cl = d[o], sf = d[o + 1], fl = d[o + 2], w = d[o + 3] * .1, vel = d[o + 4], y = PackedFloat32Array(), pt = PackedByteArray()}; var n := d.decode_u16(o + 5); o += 7; var P := PackedVector2Array(); P.resize(n); var bb := Rect2()
		for j in n: P[j] = Vector2(d.decode_u16(o + j * 4) * sc, d.decode_u16(o + j * 4 + 2) * sc); bb = Rect2(P[j], Vector2.ZERO) if j == 0 else bb.expand(P[j])
		o += n * 4
		if v.fl & 16: # pista elevada: altura real de cada ponto + marca de ponte
			for j in n: var h := d.decode_u16(o + j * 2); v.y.append((h >> 1) / 50.0 - 20.0); v.pt.append(h & 1)
			o += n * 2
		v.p = P; v.caixa = bb.grow(v.w * .5 + 3); r.vias.append(v)
	for v: Dictionary in r.vias:
		if v.fl & 4 and v.sf != TERRA and v.cl < 6 and not _alta(v, H): _fita(S[3], H, v.p, v.w * .5 + 2.3, v)
		_fita(S[v.sf], H, v.p, v.w * .5, v, r.vias)
	var ti := d.decode_u32(o); r.chao = Image.new(); r.chao.load_webp_from_buffer(d.slice(o + 4, o + 4 + ti)); r.chao.generate_mipmaps()
	r.alto = false; r.obra = null
	for v: Dictionary in r.vias: if v.y.size(): r.alto = true
	if r.alto: _viadutos(r)
	r.pistas = null
	for t: int in [3, 2, 1, 0]:
		if S[t].v.size() == 0: continue
		var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = S[t].v; A[Mesh.ARRAY_TEX_UV] = S[t].u; A[Mesh.ARRAY_COLOR] = S[t].c; A[Mesh.ARRAY_INDEX] = S[t].i
		if r.pistas == null: r.pistas = ArrayMesh.new()
		r.pistas.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); r.pistas.surface_set_material(r.pistas.get_surface_count() - 1, mats.pista[t])
	trava.lock(); prontos.append(r); trava.unlock()

## poste de concreto duplo T com cruzeta, isoladores e braco de luz, como nas ruas fotografadas (braco para -z)
func _malha_poste() -> ArrayMesh:
	var m := ArrayMesh.new(); var cc := StandardMaterial3D.new(); cc.vertex_color_use_as_albedo = true; cc.roughness = .92
	for parte in 2:
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var tronco := func(a: Vector3, b: Vector3, ra: Vector2, rb: Vector2, ux: Vector3, uz: Vector3, c: Color) -> void:
			st.set_color(c); var A := []; for e: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]: A.append([a + ux * e.x * ra.x + uz * e.y * ra.y, b + ux * e.x * rb.x + uz * e.y * rb.y])
			for i in 4:
				var p: Array = A[i]; var q: Array = A[(i + 1) % 4]; var n: Vector3 = ((p[0] + q[0]) * .5 - a).slide((b - a).normalized()).normalized(); st.set_normal(n); for v: Vector3 in [p[0], p[1], q[1], p[0], q[1], q[0]]: st.add_vertex(v)
			st.set_normal((b - a).normalized()); for v: Vector3 in [A[0][1], A[3][1], A[2][1], A[0][1], A[2][1], A[1][1]]: st.add_vertex(v)
		var X := Vector3.RIGHT; var Z := Vector3.BACK; var con := Color(.40, .385, .355)
		if parte == 0:
			tronco.call(Vector3(0, -.5, 0), Vector3(0, 9.2, 0), Vector2(.15, .20), Vector2(.075, .10), X, Z, con)
			tronco.call(Vector3(0, 8.72, -1.0), Vector3(0, 8.72, 1.0), Vector2(.05, .06), Vector2(.05, .06), X, Vector3.UP, con * .85)
			for z: float in [-.8, .15, .8]: tronco.call(Vector3(0, 8.76, z), Vector3(0, 8.93, z), Vector2(.05, .05), Vector2(.03, .03), X, Z, Color(.16, .09, .06))
			tronco.call(Vector3(0, 6.7, -.1), Vector3(0, 7.35, -1.5), Vector2(.03, .03), Vector2(.03, .03), X, Vector3.UP, Color(.45, .46, .47)); tronco.call(Vector3(0, 7.38, -1.4), Vector3(0, 7.42, -2.05), Vector2(.10, .05), Vector2(.12, .03), X, Vector3.UP, Color(.30, .31, .32))
		else: tronco.call(Vector3(0, 7.33, -1.55), Vector3(0, 7.35, -2.0), Vector2(.08, .01), Vector2(.09, .01), X, Vector3.UP, Color.WHITE)
		st.commit(m); m.surface_set_material(parte, cc if parte == 0 else mats.c_lampada)
	return m
func _fios(P: PackedVector3Array) -> ArrayMesh:
	var V := PackedVector3Array()
	for i in P.size() - 1:
		for k in [i + 1, i + 2]:
			if k >= P.size(): continue
			var d := P[i].distance_to(P[k])
			if d < 20 or d > 62: continue
			var lt := Vector3(P[k].z - P[i].z, 0, P[i].x - P[k].x) / d
			for f: Array in [[-.8, .16], [.15, .16], [.8, .16], [.12, -1.5], [-.12, -2.1], [.13, -2.3], [.12, -2.55]]:
				var ant: Vector3 = P[i] + lt * f[0] + Vector3.UP * f[1]
				for q in range(1, 6): var t := q / 5.0; var at: Vector3 = P[i].lerp(P[k], t) + lt * f[0] + Vector3.UP * (f[1] - 4.0 * (.55 if f[1] > 0.0 else .8) * t * (1 - t)); var e := Vector3(0, .022, 0); V.append_array([ant - e, ant + e, at + e, ant - e, at + e, at - e]); ant = at
			break
	if V.is_empty(): return null
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = V; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); m.surface_set_material(0, mats.fio); return m
func _novo() -> Dictionary: return {v = PackedVector3Array(), u = PackedVector2Array(), c = PackedColorArray(), i = PackedInt32Array()}
func _mm(r: Dictionary, nome: String, mesh: Mesh, l: Array, cores := false) -> void:
	if l.is_empty(): return
	var m := MultiMesh.new(); m.transform_format = MultiMesh.TRANSFORM_3D; m.use_colors = cores; m.use_custom_data = true; m.mesh = mesh; m.instance_count = l.size() / (20 if cores else 16); m.buffer = PackedFloat32Array(l); r.mms.append({nome = nome, mm = m})

## vigas, muros de arrimo, guarda-corpos e pilares das pistas elevadas (malha + colisao)
func _viadutos(r: Dictionary) -> void:
	var V := PackedVector3Array(); var NN := PackedVector3Array(); var H: PackedFloat32Array = r.H; var F: PackedVector3Array = r.faces
	var quad := func(a: Vector3, b: Vector3, c: Vector3, e: Vector3, n: Vector3, col: bool) -> void:
		var t := [a, b, c, a, c, e] if (b - a).cross(c - a).dot(n) < 0 else [a, c, b, a, e, c]
		for q: Vector3 in t:
			V.append(q); NN.append(n)
			if col: F.append(q)
	for v: Dictionary in r.vias:
		if v.y.is_empty(): continue
		var P: PackedVector2Array = v.p; var hw: float = v.w * .5; var ac := 9.0
		for j in P.size() - 1:
			var L := P[j].distance_to(P[j + 1])
			if L < .05: continue
			var d := (P[j + 1] - P[j]) / L; var m := Vector2(-d.y, d.x); var m0 := m; var m1 := m
			if j > 0 and P[j].distance_to(P[j - 1]) > .05: var x := (d + (P[j] - P[j - 1]).normalized()).normalized(); m0 = Vector2(-x.y, x.x) / maxf(x.dot(d), .5)
			if j < P.size() - 2 and P[j + 1].distance_to(P[j + 2]) > .05: var x := (d + (P[j + 2] - P[j + 1]).normalized()).normalized(); m1 = Vector2(-x.y, x.x) / maxf(x.dot(d), .5)
			var y0: float = v.y[j] + .04; var y1: float = v.y[j + 1] + .04; var pte: bool = v.pt[j] and v.pt[j + 1]
			var g0 := h_bloco(H, P[j].x, P[j].y); var g1 := h_bloco(H, P[j + 1].x, P[j + 1].y); var pt := func(p: Vector2, mm: Vector2, o: float, y: float) -> Vector3: var w := p + mm * o; return Vector3(w.x, y, w.y)
			quad.call(pt.call(P[j], m0, -hw, y0), pt.call(P[j], m0, hw, y0), pt.call(P[j + 1], m1, hw, y1), pt.call(P[j + 1], m1, -hw, y1), Vector3.UP, true)
			var alt := maxf(y0 - g0, y1 - g1)
			if alt < .25 and not pte: continue
			for sd: float in [-1.0, 1.0]:
				var nn := Vector3(m.x, 0, m.y) * sd; var e := hw + .32; var ns := maxi(1, ceili(L / 5.0))
				for kk in ns:
					var fa := float(kk) / ns; var fb := float(kk + 1) / ns; var PA := P[j].lerp(P[j + 1], fa); var PB := P[j].lerp(P[j + 1], fb); var ma := m0.lerp(m1, fa); var mb := m0.lerp(m1, fb); var ya := lerpf(y0, y1, fa); var yb := lerpf(y0, y1, fb); var ba := lerpf(g0 - 1.5, g1 - 1.5, fa); var bb := lerpf(g0 - 1.5, g1 - 1.5, fb)
					if pte: ba = ya - 1.15; bb = yb - 1.15
					# sem guarda-corpo onde outra pista se junta ou por onde alguem passa
					var pa_: bool = (v.pt[j] if kk == 0 else pte) or lerpf(y0 - g0, y1 - g1, fa) > .9; var pb_: bool = (v.pt[j + 1] if kk == ns - 1 else pte) or lerpf(y0 - g0, y1 - g1, fb) > .9
					var gca := .86 if pa_ and _livre(r, v, PA + ma * sd * (hw + .5), ya, H) else 0.0; var gcb := .86 if pb_ and _livre(r, v, PB + mb * sd * (hw + .5), yb, H) else 0.0
					quad.call(pt.call(PA, ma, sd * e, ba), pt.call(PA, ma, sd * e, ya + gca), pt.call(PB, mb, sd * e, yb + gcb), pt.call(PB, mb, sd * e, bb), nn, true)
					if gca + gcb > 0:
						quad.call(pt.call(PA, ma, sd * hw, ya - .05), pt.call(PA, ma, sd * (hw + .1), ya + gca), pt.call(PB, mb, sd * (hw + .1), yb + gcb), pt.call(PB, mb, sd * hw, yb - .05), -nn, true)
						quad.call(pt.call(PA, ma, sd * (hw + .1), ya + gca), pt.call(PA, ma, sd * e, ya + gca), pt.call(PB, mb, sd * e, yb + gcb), pt.call(PB, mb, sd * (hw + .1), yb + gcb), Vector3.UP, false)
					else: quad.call(pt.call(PA, ma, sd * hw, ya), pt.call(PA, ma, sd * e, ya), pt.call(PB, mb, sd * e, yb), pt.call(PB, mb, sd * hw, yb), Vector3.UP, false)
			if pte:
				quad.call(pt.call(P[j], m0, -hw - .32, y0 - 1.15), pt.call(P[j], m0, hw + .32, y0 - 1.15), pt.call(P[j + 1], m1, hw + .32, y1 - 1.15), pt.call(P[j + 1], m1, -hw - .32, y1 - 1.15), Vector3.DOWN, false); ac += L
				if ac > 18 and y0 - g0 > 2.2:
					var ok := true
					for o: Dictionary in r.vias:
						if o == v or not o.caixa.grow(4).has_point(P[j]): continue
						for z in o.p.size() - 1:
							var cp := Geometry2D.get_closest_point_to_segment(P[j], o.p[z], o.p[z + 1])
							if P[j].distance_to(cp) < o.w * .5 + 2.6 and _y_seg(o, z, cp, H) < y0 - 1.5: ok = false; break
					if ok:
						ac = 0.0; var bl := [[Vector2(.55, minf(hw * .42, 2.2)), g0 - 1.0, y0 - 1.9], [Vector2(.8, hw * .92), y0 - 1.95, y0 - 1.1]]
						for q: Array in bl:
							var c := [P[j] - d * q[0].x - m * q[0].y, P[j] + d * q[0].x - m * q[0].y, P[j] + d * q[0].x + m * q[0].y, P[j] - d * q[0].x + m * q[0].y]
							for w in 4: var a: Vector2 = c[w]; var b: Vector2 = c[(w + 1) % 4]; var n2 := ((a + b) * .5 - P[j]).normalized(); quad.call(Vector3(a.x, q[1], a.y), Vector3(a.x, q[2], a.y), Vector3(b.x, q[2], b.y), Vector3(b.x, q[1], b.y), Vector3(n2.x, 0, n2.y), true)
	r.faces = F
	if V.is_empty(): return
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = V; A[Mesh.ARRAY_NORMAL] = NN; r.obra = ArrayMesh.new(); r.obra.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); r.obra.surface_set_material(0, mats.concreto)
static func _alta(v: Dictionary, H: PackedFloat32Array) -> bool:
	for j in v.y.size(): if v.pt[j] or v.y[j] - h_bloco(H, v.p[j].x, v.p[j].y) > .5: return true
	return false
static func _livre(r: Dictionary, v: Dictionary, p: Vector2, y: float, H: PackedFloat32Array) -> bool:
	for o: Dictionary in r.vias:
		if o == v or not o.caixa.grow(2.4).has_point(p): continue
		for z in o.p.size() - 1:
			var cp := Geometry2D.get_closest_point_to_segment(p, o.p[z], o.p[z + 1])
			if p.distance_to(cp) < o.w * .5 + 2.4 and absf(y - _y_seg(o, z, cp, H)) < 2.2: return false
	return true
static func _y_seg(v: Dictionary, j: int, q: Vector2, H: PackedFloat32Array) -> float:
	if v.y.is_empty(): return h_bloco(H, q.x, q.y)
	return lerpf(v.y[j], v.y[j + 1], clampf(v.p[j].distance_to(q) / maxf(v.p[j].distance_to(v.p[j + 1]), .01), 0, 1))
func _fita(S: Dictionary, H: PackedFloat32Array, P: PackedVector2Array, hw: float, v: Dictionary, todas: Array = []) -> void:
	var viz := []
	if not todas.is_empty():
		for o: Dictionary in todas:
			if o.p != v.p and o.cl < 6 and o.caixa.intersects(v.caixa): viz.append(o)
	var Q := PackedVector2Array(); var Y := PackedFloat32Array(); var tem: bool = not v.y.is_empty()
	for j in P.size() - 1:
		var n := maxi(1, ceili(P[j].distance_to(P[j + 1]) / (4.0 if not viz.is_empty() else 8.0)))
		for q in n:
			Q.append(P[j].lerp(P[j + 1], float(q) / n))
			if tem: Y.append(lerpf(v.y[j], v.y[j + 1], float(q) / n))
	Q.append(P[P.size() - 1])
	if tem: Y.append(v.y[P.size() - 1])
	var c := Color(hw / 20.0, v.cl / 8.0, (v.fl >> 5) / 8.0, 1.0); var b: int = S.v.size(); var s := 0.0; var n := Q.size(); var cols := [-1.0, -.5, 0.0, .5, 1.0] if hw > 2.8 else [-1.0, 0.0, 1.0]; var K := cols.size()
	for j in n:
		var t0 := (Q[j] - Q[j - 1]).normalized() if j > 0 else (Q[1] - Q[0]).normalized(); var t1 := (Q[j + 1] - Q[j]).normalized() if j < n - 1 else t0; var t := (t0 + t1).normalized()
		if t == Vector2.ZERO: t = t1
		var m := Vector2(-t.y, t.x) * minf(1.0 / maxf(t.dot(t1), .3), 1.8)
		if j: s += Q[j].distance_to(Q[j - 1])
		# faixas pintadas somem dentro dos cruzamentos
		var curva := 0.0
		if v.fl >> 5 >= 3: # faixa continua (proibido ultrapassar) nas curvas
			var ia := maxi(j - 6, 0); var ib := mini(j + 6, n - 1)
			if ib - j > 1 and j - ia > 1: curva = absf((Q[j] - Q[ia]).angle_to(Q[ib] - Q[j]))
		c.a = .75 if curva > .10 else 1.0
		for o: Dictionary in viz:
			if not o.caixa.has_point(Q[j]): continue
			for z in o.p.size() - 1:
				var dz: Vector2 = o.p[z + 1] - o.p[z]
				if absf(t.cross(dz.normalized())) > .35 and Q[j].distance_to(Geometry2D.get_closest_point_to_segment(Q[j], o.p[z], o.p[z + 1])) < o.w * .5 + 2.0: c.a = 0.0; break
			if c.a == 0.0: break
		for x: float in cols: var p := Q[j] + m * hw * x; S.v.append(Vector3(p.x, (Y[j] if tem else h_bloco(H, p.x, p.y)) + .04, p.y)); S.u.append(Vector2(hw * x, s)); S.c.append(c)
		if j:
			for q in K - 1: var a := b + (j - 1) * K + q; S.i.append_array([a, a + K, a + 1, a + 1, a + K, a + K + 1])
	# pontas redondas para fechar os cruzamentos
	c.a = 0.0
	for e in 2:
		var p0 := Q[0 if e == 0 else n - 1]; var b0: int = S.v.size(); var ye := Y[0 if e == 0 else n - 1] if tem else 0.0; S.v.append(Vector3(p0.x, (ye if tem else h_bloco(H, p0.x, p0.y)) + .035, p0.y)); S.u.append(Vector2.ZERO); S.c.append(c)
		for q in 12: var p := p0 + Vector2.from_angle(q * TAU / 12) * hw; S.v.append(Vector3(p.x, (ye if tem else h_bloco(H, p.x, p.y)) + .035, p.y)); S.u.append(Vector2(hw, 0)); S.c.append(c); S.i.append_array([b0, b0 + 1 + q, b0 + 1 + (q + 1) % 12])

# ------------------------------------------------------------------ relevo distante
func _longe(g: Vector2) -> void:
	if longe_novo != null and longe_task >= 0:
		WorkerThreadPool.wait_for_task_completion(longe_task); longe_task = -1; no_longe.mesh = longe_novo[0]; longe_centro = longe_novo[1]; mats.longe.set_shader_parameter("centro", longe_centro); no_longe.position = local(longe_centro); no_longe.reset_physics_interpolation(); longe_novo = null
	elif longe_task < 0 and g.distance_to(longe_centro) > 900.0: longe_task = WorkerThreadPool.add_task(_montar_longe.bind(Vector2(snappedf(g.x, 90), snappedf(g.y, 90))))
func _montar_longe(c: Vector2) -> void:
	var M := 141; var V := PackedVector3Array(); var NN := PackedVector3Array(); var C := PackedColorArray(); var I := PackedInt32Array(); V.resize(M * M); NN.resize(M * M); C.resize(M * M)
	for j in M:
		for i in M:
			var x := (i - 70) * 90.0; var z := (j - 70) * 90.0; var gx := c.x + x; var gz := c.y + z; var y := h_longe(gx, gz); var n := Vector3(h_longe(gx - 90, gz) - h_longe(gx + 90, gz), 180, h_longe(gx, gz - 90) - h_longe(gx, gz + 90)).normalized(); var q := j * M + i
			V[q] = Vector3(x, y, z); NN[q] = n; C[q] = Color(fposmod(sin(gx * .0013) * cos(gz * .0017) * 3.0, 1.0), smoothstep(.965, .90, n.y), 1.0 if y < -2.0 else 0.0)
	for j in M - 1:
		for i in M - 1: var a := j * M + i; I.append_array([a, a + 1, a + M, a + 1, a + M + 1, a + M])
	var ar := []; ar.resize(Mesh.ARRAY_MAX); ar[Mesh.ARRAY_VERTEX] = V; ar[Mesh.ARRAY_NORMAL] = NN; ar[Mesh.ARRAY_COLOR] = C; ar[Mesh.ARRAY_INDEX] = I
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar); m.surface_set_material(0, mats.longe); longe_novo = [m, c]

# ------------------------------------------------------------------ capim perto da camera
const CC := 24.0
var capim := {}; var capim_ped := {}; var capim_ok: Array = []; var capim_raio := 3; var capim_dens := 1.0; var malha_capim: ArrayMesh
func _malha_capim() -> void:
	var V := PackedVector3Array(); var U := PackedVector2Array(); var I := PackedInt32Array()
	for k in 2:
		var d := Vector3(cos(k * PI / 2 + .3), 0, sin(k * PI / 2 + .3)) * .55; var b := V.size(); V.append_array([-d, d, d + Vector3.UP, -d + Vector3.UP]); U.append_array([Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)]); I.append_array([b, b + 1, b + 2, b, b + 2, b + 3])
	var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = V; A[Mesh.ARRAY_TEX_UV] = U; A[Mesh.ARRAY_INDEX] = I; malha_capim = ArrayMesh.new(); malha_capim.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A); malha_capim.surface_set_material(0, mats.capim)
func _capim(g: Vector2) -> void:
	if malha_capim == null: _malha_capim()
	mats.capim.set_shader_parameter("alcance", capim_raio * CC)
	trava.lock(); var nv := capim_ok; capim_ok = []; trava.unlock()
	for r in nv:
		WorkerThreadPool.wait_for_task_completion(capim_ped[r[0]]); capim_ped.erase(r[0]); var mi := MultiMeshInstance3D.new(); mi.multimesh = r[1]; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.position = local(Vector2(r[0]) * CC); add_child(mi); mi.reset_physics_interpolation(); capim[r[0]] = mi
	var c := Vector2i(floori(g.x / CC), floori(g.y / CC))
	for k in capim.keys():
		if maxi(absi(k.x - c.x), absi(k.y - c.y)) > capim_raio + 1: capim[k].queue_free(); capim.erase(k)
	for an in capim_raio + 1:
		for dx in range(-an, an + 1):
			for dz in range(-an, an + 1):
				var k := c + Vector2i(dx, dz)
				if maxi(absi(dx), absi(dz)) != an or capim.has(k) or capim_ped.has(k) or capim_ped.size() >= 3: continue
				var b = blocos.get(chave((Vector2(k) + Vector2(.5, .5)) * CC))
				if b: capim_ped[k] = WorkerThreadPool.add_task(_montar_capim.bind(k, b.H, b.cores, b.vias, b.k, b.caixas))
func _montar_capim(k: Vector2i, H: PackedFloat32Array, cores: PackedColorArray, vias: Array, bk: Vector2i, cx: PackedFloat32Array) -> void:
	var rg := RandomNumberGenerator.new(); rg.seed = hash(k); var o := Vector2(k) * CC - Vector2(bk) * CS; var ret := Rect2(o, Vector2(CC, CC)); var segs := []; var cas := []; var F := PackedFloat32Array()
	for v in vias:
		if v.caixa.intersects(ret):
			for j in v.p.size() - 1:
				if Rect2(v.p[j], Vector2.ZERO).expand(v.p[j + 1]).grow(v.w * .5 + 3).intersects(ret): segs.append([v.p[j], v.p[j + 1], v.w * .5 + (2.5 if v.fl & 4 and v.sf != TERRA else .15)])
	for i in range(0, cx.size(), 7):
		if Vector2(cx[i], cx[i + 1]).distance_to(o + Vector2(12, 12)) < 17 + (cx[i + 3] + cx[i + 4]) * .5: cas.append([Vector2(cx[i], cx[i + 1]), cx[i + 2], cx[i + 3] * .5 + .3, cx[i + 4] * .5 + 1.0])
	for i in int(620 * capim_dens):
		var p := o + Vector2(rg.randf(), rg.randf()) * CC; var t := rg.randf()
		if p.x < 0 or p.y < 0 or p.x >= CS or p.y >= CS: continue
		var c: Color = cores[clampi(roundi(p.y / ST), 0, N) * (N + 1) + clampi(roundi(p.x / ST), 0, N)]; var w := p + Vector2(bk) * CS; var man := sin(w.x * .11 + sin(w.y * .07) * 2) * sin(w.y * .13 + 1.7) * .5 + .5
		if t > (.25 + man * .85) * (1 - c.r * .82) * (1 - c.g) * (1 - c.b * .72) * (1 - c.a * .9): continue
		var ruim := false
		for s: Array in segs: if p.distance_to(Geometry2D.get_closest_point_to_segment(p, s[0], s[1])) < s[2]: ruim = true; break
		if ruim or (marcos_piso.is_valid() and marcos_piso.call(w, h_bloco(H, p.x, p.y) + .5)): continue
		for h: Array in cas: var q: Vector2 = (p - h[0]).rotated(h[1]); if absf(q.x) < h[2] and absf(q.y) < h[3]: ruim = true; break
		if ruim: continue
		var a := rg.randf() * TAU; var e := rg.randf_range(.55, 1.15); var y := e * rg.randf_range(.45, .85); var g := rg.randf_range(.8, 1.15); var vd := smoothstep(.35, .8, man)
		F.append_array([cos(a) * e, 0.0, sin(a) * e, p.x - o.x, 0.0, y, 0.0, h_bloco(H, p.x, p.y) - .03, -sin(a) * e, 0.0, cos(a) * e, p.y - o.y, g * lerpf(1.0, .70, vd), g * lerpf(.94, .92, vd), g * lerpf(.80, .55, vd), rg.randf()])
	var m := MultiMesh.new(); m.transform_format = MultiMesh.TRANSFORM_3D; m.use_custom_data = true; m.mesh = malha_capim; m.instance_count = F.size() / 16
	if F.size(): m.buffer = F
	trava.lock(); capim_ok.append([k, m]); trava.unlock()

# ------------------------------------------------------------------ colisores perto do carro
func colisores(g: Vector2, dt: float) -> void:
	_col_t -= dt
	if _col_t > 0: return
	_col_t = .15; var ach := []; var c := chave(g)
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			var k := c + Vector2i(dx, dz); var b = blocos.get(k)
			if not b: continue
			var p := g - Vector2(k) * CS
			if p.x < -70 or p.y < -70 or p.x > CS + 70 or p.y > CS + 70: continue
			var X: PackedFloat32Array = b.caixas
			for i in range(0, X.size(), 7):
				var ex := absf(X[i] - p.x); var ez := absf(X[i + 1] - p.y); var rr := (X[i + 3] + X[i + 4]) * .5
				if ex < 35 + rr and ez < 35 + rr: ach.append([ex * ex + ez * ez - rr * rr, k, X[i], X[i + 1], X[i + 2], X[i + 3], X[i + 5], X[i + 4], X[i + 6]])
			for v: Vector2 in b.duros:
				if absf(v.x - p.x) < 22 and absf(v.y - p.y) < 22: ach.append([v.distance_squared_to(p), k, v.x, v.y, 0.0, .34, 5.0, .34, h_bloco(b.H, v.x, v.y)])
	ach.sort_custom(func(a, b): return a[0] < b[0])
	for i in corpos.size():
		var b: StaticBody3D = corpos[i]
		if i < ach.size():
			var a: Array = ach[i]; var s: BoxShape3D = b.get_child(0).shape; s.size = Vector3(a[5], a[6] + 2, a[7]); b.transform = Transform3D(Basis(Vector3.UP, a[4]), local(Vector2(a[1]) * CS + Vector2(a[2], a[3]), a[8] + a[6] * .5 - 1))
		elif b.position.y > -800: b.position.y = -900 - i * 5

func postes_perto(g: Vector2, n: int) -> Array:
	var l := []; var c := chave(g)
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			var k := c + Vector2i(dx, dz); var b = blocos.get(k)
			if b:
				for p: Vector3 in b.postes: var q := Vector2(p.x, p.z) + Vector2(k) * CS; var e := q.distance_squared_to(g); if e < 8100: l.append([e, local(q, p.y)])
	l.sort_custom(func(a, b): return a[0] < b[0]); return l.slice(0, n)
## (km percorrido, distancia ate a rota, posicao, direcao)
func na_rota(g: Vector2) -> Array:
	var m := 1e18; var r := [0.0, 0.0, rota[0], Vector2.DOWN]
	for i in rota.size() - 1:
		var q := Geometry2D.get_closest_point_to_segment(g, rota[i], rota[i + 1]); var e := q.distance_squared_to(g)
		if e < m: m = e; r = [rota_km[i] + rota[i].distance_to(q) / 1000.0, 0.0, q, (rota[i + 1] - rota[i]).normalized()]
	r[1] = sqrt(m); return r
func _exit_tree() -> void:
	for k in pedidos: WorkerThreadPool.wait_for_task_completion(pedidos[k])
	for k in capim_ped: WorkerThreadPool.wait_for_task_completion(capim_ped[k])
	if longe_task >= 0: WorkerThreadPool.wait_for_task_completion(longe_task)
