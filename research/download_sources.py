from pathlib import Path
import urllib.request
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).parent/'sources'
urls={
 '82E02.pdf':'https://www.ka-electronics.com/images/SSL/ssl_82E02.pdf',
 '82E242.pdf':'https://www.ka-electronics.com/images/SSL/ssl_82E242.pdf',
 '82E242-eco.pdf':'https://www.ka-electronics.com/images/SSL/ssl_82E242_eco.pdf',
 '82E27.pdf':'https://www.ka-electronics.com/images/SSL/ssl_82E27.pdf',
 '4000G-service.pdf':'https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL-4000G-Console-Service-Manual-v1_1.pdf',
 '611-calibration.pdf':'https://funkwerkes.com/web/wp-content/techdocs/MixedProAudio/SSL/611-I_O-Module-Calibration.pdf'}
def get(kv):
 name,url=kv
 try:
  data=urllib.request.urlopen(url,timeout=30).read(); (root/name).write_bytes(data);return name,len(data)
 except Exception as e:return name,str(e)
print(list(ThreadPoolExecutor(6).map(get,urls.items())))
