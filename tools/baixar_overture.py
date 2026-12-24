import sys,os,time,re
import pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq, pyarrow.compute as pc
theme,typ,out,cols=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4].split(',')
p=re.match(r'https?://(?:[^@]*@)?([^:/]+):(\d+)',os.environ['HTTPS_PROXY'])
s3=fs.S3FileSystem(anonymous=True,region='us-west-2',tls_ca_file_path='/root/.ccr/ca-bundle.crt',proxy_options={'scheme':'http','host':p[1],'port':int(p[2])}) if 'tls_ca_file_path' in (fs.S3FileSystem.__init__.__doc__ or '') else fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options={'scheme':'http','host':p[1],'port':int(p[2])})
t=time.time()
d=ds.dataset(f'overturemaps-us-west-2/release/2026-12-16.0/theme={theme}/type={typ}/',filesystem=s3,format='parquet')
print(d.schema.names,flush=True)
x0,y0,x1,y1=-39.16,-5.06,-38.42,-3.68
b=lambda n:ds.field('bbox',n)
f=(b('xmin')<x1)&(b('xmax')>x0)&(b('ymin')<y1)&(b('ymax')>y0)
tb=d.to_table(columns=cols,filter=f)
pq.write_table(tb,out); print(tb.num_rows,time.time()-t)
