"""Exploratory ZIP central directory only. No row reads."""
from tools_light import *
import struct
for y,uid,n in [(2024,'d6024771-f068-414a-8476-656e5fb83aea',351971255),(2025,'04e2d968-76a5-4433-91c2-c1d5d43147c0',351922799)]:
    url=f'https://dadosabertos.aneel.gov.br/dataset/ced06b4c-45a5-4cae-8a7e-f576ffc3b412/resource/{uid}/download/ocorrencias-emergenciais-rede-distribuicao-{y}.zip'
    buf=download(url,n-4096,n-1,n)
    end=buf.rindex(b'PK\x05\x06')
    num,sz,off=struct.unpack_from('<HII',buf,end+10)
    assert num==1 and off+sz==n-4096+end
    c=buf[end-sz:end]
    assert c[:4]==b'PK\x01\x02'
    crc,compressed,plain,namelen=struct.unpack_from('<IIIH',c,16)
    file=c[46:46+namelen].decode('latin1')
    print('Exploratory',y,'members',num,'CSV name',file,'CRC32',hex(crc),'compressed',compressed,'uncompressed',plain,guard(),flush=True)
