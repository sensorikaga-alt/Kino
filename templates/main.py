from flask import Flask, render_template, request
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

BASE_URL = "https://uzbeklar.biz"

def parse_movies(html_content ):
    """Kinolar ro'yxatini HTML dan ajratib oladi"""
    soup = BeautifulSoup(html_content, 'lxml')
    movies = []
    for item in soup.find_all('div', class_='short-item'):
        title_tag = item.find('a', class_='short-title')
        img_tag = item.find('img', class_='poster')
        link_tag = item.find('a', class_='short-img')
        
        if title_tag and img_tag and link_tag:
            # Kino ID sini linkdan ajratib olish
            try:
                movie_id = link_tag['href'].split('/')[-1].split('-')[0]
            except (IndexError, ValueError):
                continue

            movies.append({
                'id': movie_id,
                'title': title_tag.text.strip(),
                'image': BASE_URL + img_tag['src'],
                'url': link_tag['href']
            })
    return movies

@app.route('/')
def index():
    """Bosh sahifa - eng yangi kinolarni ko'rsatadi"""
    try:
        response = requests.get(BASE_URL)
        response.raise_for_status()
        movies = parse_movies(response.text)
        return render_template('index.html', movies=movies)
    except requests.RequestException as e:
        return f"Xatolik yuz berdi: {e}", 500

@app.route('/qidirish', methods=['GET', 'POST'])
def search():
    """Kino qidirish sahifasi"""
    if request.method == 'POST':
        query = request.form.get('story')
        search_url = f"{BASE_URL}/index.php?do=search"
        payload = {
            'do': 'search',
            'subaction': 'search',
            'story': query
        }
        try:
            response = requests.post(search_url, data=payload)
            response.raise_for_status()
            movies = parse_movies(response.text)
            return render_template('qidirish.html', movies=movies, query=query)
        except requests.RequestException as e:
            return f"Qidirishda xatolik: {e}", 500
    return render_template('qidirish.html', movies=[], query=None)

@app.route('/kino/<movie_id>')
def kino(movie_id):
    """Tanlangan kino sahifasi"""
    # To'liq URL ni `movie_id` orqali topish qiyin, shuning uchun
    # to'g'ridan-to'g'ri `uzbeklar.biz` saytiga yo'naltiramiz.
    # Agar to'liq parser kerak bo'lsa, har bir kino linkini saqlab borish kerak.
    # Bu yerda taxminiy link yaratamiz.
    kino_url = f"{BASE_URL}/{movie_id}-kino-nomi.html" # Bu taxminiy, aniq link boshqacha bo'lishi mumkin
    
    try:
        # Asl saytdan kino ma'lumotlarini olishga harakat qilamiz
        # Bu qism murakkabroq, chunki ID dan linkni tiklash kerak.
        # Eng oson yo'li - qidiruv yoki bosh sahifadan kelgan aniq URL ni ishlatish.
        # Hozircha, bizda faqat ID bor, shuning uchun pleyerni to'g'ridan-to'g'ri ko'rsatamiz.
        
        # `uzbeklar.biz` saytining pleyer strukturasi bo'yicha iframe yaratamiz
        # Bu yerda video faylning to'g'ridan-to'g'ri manzilini topish kerak bo'ladi,
        # bu esa qo'shimcha parsingni talab qiladi.
        # Hozircha, soddalashtirilgan yechim sifatida, kino sahifasiga link beramiz.
        
        # Keling, kino sahifasini parse qilib, pleyer manzilini topamiz.
        # Buning uchun bizga kino sahifasining to'liq URL manzili kerak.
        # So'rovda to'liq URLni berish orqali bu muammoni hal qilish mumkin.
        full_url = request.args.get('url')
        if not full_url:
            return "Kino manzili topilmadi!", 404

        response = requests.get(full_url)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'lxml')
        
        title = soup.find('h1', class_='short-title').text.strip()
        description = soup.find('div', itemprop='description').text.strip()
        
        # Pleyer iframe manzilini topish
        player_iframe = soup.find('div', class_='tabs-b video-box').find('iframe')
        player_src = player_iframe['src'] if player_iframe else None

        kino_data = {
            'title': title,
            'description': description,
            'player_src': BASE_URL + player_src if player_src and player_src.startswith('/') else player_src
        }
        
        return render_template('kino.html', kino=kino_data)

    except requests.RequestException as e:
        return f"Kino sahifasini yuklashda xatolik: {e}", 500
    except Exception:
        return "Kino ma'lumotlarini olishda xatolik yuz berdi.", 500

if __name__ == '__main__':
    app.run(debug=True)
