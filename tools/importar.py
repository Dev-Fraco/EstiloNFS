"""Grava as opcoes de importacao: compressao de GPU + mipmaps (sem isso a imagem chia no celular)."""
import glob,os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../game/textures'))
for f in glob.glob('*.jpg')+glob.glob('*.png'):
    n='_nor' in f and 'fachada' not in f; hq=f.startswith(('fachada','folhas','rocha','alvenaria'))
    open(f+'.import','w').write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://textures/{f}"\n\n[params]\n\ncompress/mode=2\ncompress/high_quality={str(hq).lower()}\ncompress/normal_map={1 if n else 2}\nmipmaps/generate=true\nmipmaps/limit=-1\ndetect_3d/compress_to=0\n')
