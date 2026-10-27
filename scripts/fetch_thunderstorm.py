import urllib.request, re

url = 'https://www.99csw.com/book/5610/index.htm'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
try:
    html = urllib.request.urlopen(req, timeout=15).read().decode('utf-8', errors='ignore')
    print('html len =', len(html))
    links = re.findall(r'<a href="(/book/5610/\d+\.htm)">([^<]+)</a>', html)
    print('Found links:', len(links))
    for h, t in links:
        print(h, t)
except Exception as e:
    print('Error:', e)
