import base64, pathlib, re, struct, zlib
root = pathlib.Path(__file__).resolve().parent
source = (root / 'index.html').read_text(encoding='utf-8')
raw = base64.b64decode(re.search(r'data:image/png;base64,([A-Za-z0-9+/=]+)', source).group(1))
assert raw[:8] == b'\x89PNG\r\n\x1a\n'
pos = 8
parts = []
while pos < len(raw):
    length = struct.unpack('>I', raw[pos:pos+4])[0]
    kind = raw[pos+4:pos+8]
    data = raw[pos+8:pos+8+length]
    if kind == b'IHDR':
        w,h,depth,ctype,compression,filter_method,interlace = struct.unpack('>IIBBBBB',data)
    elif kind == b'IDAT':
        parts.append(data)
    pos += length+12
assert (depth,ctype,compression,filter_method,interlace)==(8,2,0,0,0)
stride = w*3
pixels = zlib.decompress(b''.join(parts))
assert len(pixels)==h*(stride+1)
rows=[]
previous=bytearray(stride)
def paeth(a,b,c):
    p=a+b-c
    pa,pb,pc=abs(p-a),abs(p-b),abs(p-c)
    return a if pa<=pb and pa<=pc else (b if pb<=pc else c)
for y in range(h):
    kind=pixels[y*(stride+1)]
    row=bytearray(pixels[y*(stride+1)+1:(y+1)*(stride+1)])
    for i in range(stride):
        a=row[i-3] if i>=3 else 0
        b=previous[i]
        c=previous[i-3] if i>=3 else 0
        offset=(0,a,b,(a+b)//2,paeth(a,b,c))[kind]
        row[i]=(row[i]+offset)&255
    rows.append(row)
    previous=row
def chunk(k,d):
    return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
for n in (192,512):
    scale=0.68*n/max(w,h)
    tw,th=round(w*scale),round(h*scale)
    left,top=(n-tw)//2,(n-th)//2
    output=[]
    for y in range(n):
        line=bytearray([255]*(n*3))
        if top<=y<top+th:
            src=rows[min(h-1,int((y-top)*h/th))]
            for x in range(tw):
                sx=min(w-1,int(x*w/tw))*3
                ix=(left+x)*3
                line[ix:ix+3]=src[sx:sx+3]
        output.append(b'\x00'+line)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(output),9))+chunk(b'IEND',b'')
    (root/f'icon-{n}.png').write_bytes(png)
print('Generated Grecia García icons: 192x192 and 512x512')
