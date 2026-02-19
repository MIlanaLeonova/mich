import random

import requests
from bs4 import BeautifulSoup
import json
import csv
import time

# url = 'http://health-diet.ru/table_calorie/?utm_source=leftMenu&utm_medium=table_calorie'
#чтобы сайт не подумал что мы бот
headers = {
    "Accept": '*/*',
    'User-Agent': "Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Mobile Safari/537.36"
}
# req = requests.get(url, headers=headers)
# src = req.text
#сохраняем код себе
# with open('index.html1', encoding='utf-8') as f:
#     src = f.read()
#список категорий
# all_categories = {}
# soup = BeautifulSoup(src, 'lxml')
# all_products_hrefs = soup.find_all(class_ ='mzr-tc-group-item-href')
# for item in all_products_hrefs:
#     item_text = item.text
#     #показываем полный путь с доменом
#     item_url = 'http://health-diet.ru' + item.get('href')
#
#     all_categories[item_text] = item_url
#
# #сохраняем в json
# with open('all_categories.json', 'w', encoding='utf-8') as f:
#     json.dump(all_categories, f, indent =4 ,ensure_ascii=False)

#создаем папку
with open('data/all_categories.json', encoding='utf-8') as f:
    all_categories = json.load(f)

iterations_count = int(len(all_categories)) - 1
print(f'Всего итераций: {iterations_count}')

count = 0
for category_name, category_href in all_categories.items():
        rep = [',', ' ', '-', "'"]
        for item in rep:
            if item in category_name:
                category_name = category_name.replace(item, '_')

        req = requests.get(url = category_href, headers = headers)
        src = req.text

        with open(f'data/{count}_{category_name}.html', 'w', encoding='utf-8') as f:
            f.write(src)

        with open(f'data/{count}_{category_name}.html', encoding='utf-8') as f:
            src = f.read()

        soup = BeautifulSoup(src, 'lxml')

        alert_block = soup.find(class_='uk-alert-danger')
        if alert_block is not None:
            continue

        table_head = soup.find(class_= 'uk-overflow-container').find('tr').find_all('th')
        product = table_head[0].text
        calories = table_head[1].text
        proteins = table_head[2].text
        fats = table_head[3].text
        carbohydrates = table_head[4].text

        #записываем данные в таблицу
        with open(f'data/{count}_{category_name}.csv', 'w', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(
                (
                    product,
                    calories,
                    proteins,
                    fats,
                    carbohydrates
                )
            )

        products_data = soup.find(class_ = 'uk-overflow-container').find('tbody').find_all('tr')

        product_info = []
        for item in products_data:
            product_tds = item.find_all('td')
            title = product_tds[0].find('a').text
            calories = product_tds[1].text
            proteins = product_tds[2].text
            fats = product_tds[3].text
            carbohydrates = product_tds[4].text

            product_info.append(
                {
                    'title': title,
                    'calories': calories,
                    'proteins': proteins,
                    'fats': fats,
                    'carbohydrates': carbohydrates
                }
            )

            # записываем данные в таблицу
            with open(f'data/{count}_{category_name}.csv', 'a', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(
                    (
                        title,
                        calories,
                        proteins,
                        fats,
                        carbohydrates
                    )
                )

        with open(f'data/{count}_{category_name}.json', 'a', encoding='utf-8') as f:
            json.dump(product_info, f, ensure_ascii=False, indent=4)

        count += 1
        print(f'# Итерация {count}, {category_name} записан...')
        iterations_count -= 1

        if iterations_count == 0:
            print("Работа окончена")
            break

        print(f"Осталось итераций: {iterations_count}")
        time.sleep(random.randrange(2, 4))

