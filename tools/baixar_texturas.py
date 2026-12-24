"""Baixa texturas CC0 do Poly Haven. Cor ja sai multiplicada pela oclusao (AO); normal em arquivo separado."""
import json,urllib.request,io,os,sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/textures')
T={'asfalto':'clean_asphalt','calcamento':'cobblestone_floor_04','terra':'red_laterite_soil_stones','sertao':'withered_grass','pedrisco':'rocky_trail_02','rocha':'rock_boulder_cracked','rocha_macro':'aerial_ground_rock',
 'lama':'mud_cracked_dry_03','areia':'sand_01','telha':'ceramic_roof_01','reboco':'painted_plaster_wall','descascado':'worn_plaster_wall','tijolo':'castle_brick_07','calcada':'concrete_pavers_02','alvenaria':'stone_wall','concreto':'concrete_wall_008'}
def go(kv):
    n,a=kv
    req=lambda u: urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'texture-fetch/1.0'}),timeout=60).read()
    f=json.loads(req('https://api.polyhaven.com/files/'+a)); im=lambda k: np.asarray(Image.open(io.BytesIO(req(f[k]['1k']['jpg']['url']))).convert('RGB'),float)/255
    c=im('Diffuse'); ao=im('AO')[...,:1] if 'AO' in f else im('arm')[...,:1] if 'arm' in f else 1.
    Image.fromarray((np.clip(c*(.25+.75*ao),0,1)*255).astype('u1')).save(f'{OUT}/{n}_cor.jpg',quality=90); Image.fromarray((im('nor_gl')*255).astype('u1')).save(f'{OUT}/{n}_nor.jpg',quality=92); return n
print(list(ThreadPoolExecutor(8).map(go,T.items())))
