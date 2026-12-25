class_name Rapidez
extends CanvasLayer
## Sensacao de velocidade: borrao nas bordas, riscos de vento, poeira passando e tremor da camera.
var carro: Carro; var cam: Camera3D; var r: ColorRect; var m: ShaderMaterial; var po: GPUParticles3D; var pmat: ParticleProcessMaterial; var ligado := true; var nivel := 0.0; var _q: StandardMaterial3D; var _malha: QuadMesh
func _ready() -> void:
	layer = -1; r = ColorRect.new(); r.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; m = ShaderMaterial.new(); m.shader = load("res://shaders/velocidade.gdshader"); r.material = m; r.visible = false; add_child(r)
	po = GPUParticles3D.new(); po.amount = 90; po.lifetime = .9; po.local_coords = false; po.fixed_fps = 0; po.emitting = false; po.interpolate = false; po.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; po.visibility_aabb = AABB(Vector3(-80, -10, -200), Vector3(160, 40, 400)); po.transform_align = GPUParticles3D.TRANSFORM_ALIGN_DISABLED
	pmat = ParticleProcessMaterial.new(); pmat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; pmat.emission_box_extents = Vector3(9, 2.2, 30); pmat.gravity = Vector3(.3, -.1, 0); pmat.direction = Vector3(1, .3, 0); pmat.initial_velocity_min = .2; pmat.initial_velocity_max = 1.2; pmat.scale_min = .5; pmat.scale_max = 1.3; po.process_material = pmat
	_malha = QuadMesh.new(); _malha.size = Vector2(.035, 1); _malha.orientation = PlaneMesh.FACE_Y; _q = StandardMaterial3D.new(); _q.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; _q.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; _q.albedo_color = Color(.95, .92, .85, .35); _q.cull_mode = BaseMaterial3D.CULL_DISABLED; _malha.material = _q; po.draw_pass_1 = _malha; add_child(po)
func passo(dt: float, ativo: bool, noite: float) -> void:
	var v := carro.kmh if ativo and ligado else 0.0; var n := clampf((v - 60) / 160.0, 0, 1) * .62 + clampf((v - 220) / 460.0, 0, 1) * .38
	if ativo and carro.nitro and carro.tanque > 0 and v > 15: n = minf(n + .18, 1)
	nivel = lerpf(nivel, n, 1 - exp(-dt * 5)); r.visible = nivel > .02; m.set_shader_parameter("forca", nivel * .17); m.set_shader_parameter("risco", smoothstep(.38, 1.0, nivel)); m.set_shader_parameter("t", fmod(Time.get_ticks_msec() / 1000.0, 1000.0))
	po.emitting = v > 45
	if v > 45: # poeira parada no ar: quem passa por ela e o carro; o risco estica com a velocidade
		var f := carro.linear_velocity.normalized(); po.global_position = carro.global_position + f * (14 + v * .14) + Vector3(0, 1.6, 0); po.global_basis = Basis.looking_at(f if absf(f.y) < .9 else Vector3.FORWARD); pmat.emission_box_extents.z = 20 + v * .16; _malha.size = Vector2(.02 + v * .00004, clampf(v / 3.6 * .035, .25, 5.0)); _q.albedo_color.a = lerpf(.30, .10, noite) * clampf((v - 45) / 80, .0, 1)
func tremor() -> Vector3:
	var a := nivel * nivel * .055; return Vector3(randf() - .5, randf() - .5, 0) * a
