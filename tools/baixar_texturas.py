"""Baixa texturas CC0 do Poly Haven e reduz para o celular."""
import json,urllib.request,io,sys,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
OUT=os.path.join(os.path.dirname(__file__),'../game/textures')
T={'asfalto':'clean_asphalt','calcamento':'cobblestone_floor_08','terra':'red_laterite_soil_stones','sertao':'dry_ground_rocks','rocha':'rock_face_03','lama':'mud_cracked_dry_riverbed_002','areia':'sand_01','telha':'clay_roof_tiles_02','reboco':'plastered_wall','calcada':'concrete_floor_worn_02','muro_pedra':'large_sandstone_blocks_01'}
def go(kv):
    n,a=kv
    def req(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'texture-fetch/1.0'}),timeout=60).read()
    f=json.loads(req('https://api.polyhaven.com/files/'+a))
    for k,s in(('Diffuse','cor'),('nor_gl','nor')):
        im=Image.open(io.BytesIO(req(f[k]['1k']['jpg']['url']))).convert('RGB')
        if s=='nor' and n in('telha','reboco','calcada','areia'): continue
        im.save(f'{OUT}/{n}_{s}.jpg',quality=88)
    return n
print(list(ThreadPoolExecutor(6).map(go,T.items())))
