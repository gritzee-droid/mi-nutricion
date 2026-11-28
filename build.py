import pathlib, struct, zlib, math
def chunk(k,d): return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
for n in (192,512):
 rows=[]
 for y in range(n):
  row=bytearray()
  for x in range(n):
   u,v=x/n,y/n
   a=((u-.40)/.19)**2+((v-.54)/.25)**2
   b=((u-.60)/.19)**2+((v-.54)/.25)**2
   leaf=((u-.58)/.12)**2+((v-.23)/.05)**2
   white=(min(a,b)<1 or leaf<1)
   row.extend((255,255,255) if white else (0,57,166))
  rows.append(b'\x00'+row)
 data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')
 pathlib.Path(f'icon-{n}.png').write_bytes(data)
