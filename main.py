import asyncio
import re
from playwright.async_api import async_playwright

async def get_all_gases(page):
    """Извлекает все газы из блока 'Состав:' внутри инфобокса."""
    print("🔹 Поиск блока 'Состав' в инфобоксе...")
    locator = page.locator("table.infobox td:has-text('Состав')")
    if not await locator.count():
        print("⚠️ Блок 'Состав' не найден")
        return {}

    td = locator.first
    await td.scroll_into_view_if_needed()
    await asyncio.sleep(0.5)
    text = await td.inner_text()

    gases = {}
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        m = re.search(r"(\d{1,3}[.,]\d{1,2})\s?%\s*—\s*([^\(\n]+)", line)
        if m:
            gases[m.group(2).strip().lower()] = float(m.group(1).replace(",", "."))
            continue
        m2 = re.search(r"(?:Около\s*)?(\d{1,3}[.,]?\d*)\s?%\s*([^\(\n]+)", line)
        if m2:
            gases[m2.group(2).strip().lower()] = float(m2.group(1).replace(",", "."))

    return gases


async def positive_test_all_gases():
    """Позитивный тест: возвращает состав атмосферы"""
    print("\n🔹 [Позитивный тест] Проверяем состав атмосферы...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=300)
        context = await browser.new_context(locale="ru-RU", viewport={"width":1280, "height":800})
        page = await context.new_page()
        try:
            print("  Шаг: Открываем главную страницу Википедии")
            await page.goto("https://ru.wikipedia.org/")
            print("  Шаг: Вводим 'Земля' в поиск и нажимаем Enter")
            await page.fill("input[name='search']", "Земля")
            await page.keyboard.press("Enter")
            await page.wait_for_selector("#firstHeading")
            await asyncio.sleep(0.5)

            heading = await page.text_content("#firstHeading")
            if "Земля" not in heading:
                raise AssertionError("Открыта не статья о Земле!")

            print("  Шаг: Извлекаем состав атмосферы")
            gases = await get_all_gases(page)
            return gases
        finally:
            await context.close()
            await browser.close()


async def negative_test_oxygen_not_25():
    """Негативный тест: возвращает текущее значение кислорода"""
    print("\n🔹 [Негативный тест] Проверка, что кислород ≠ 25%...")
    current_oxygen = None
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=300)
        context = await browser.new_context(locale="ru-RU")
        page = await context.new_page()
        try:
            print("  Шаг: Открываем главную страницу Википедии")
            await page.goto("https://ru.wikipedia.org/")
            print("  Шаг: Вводим 'Земля' в поиск и нажимаем Enter")
            await page.fill("input[name='search']", "Земля")
            await page.keyboard.press("Enter")
            await page.wait_for_selector("#firstHeading")
            await asyncio.sleep(0.5)

            print("  Шаг: Извлекаем состав атмосферы")
            gases = await get_all_gases(page)
            current_oxygen = gases.get("кислород")

            if current_oxygen is None:
                raise AssertionError("Кислород не найден в составе атмосферы")
            elif abs(current_oxygen - 25.0) < 0.01:
                raise AssertionError(f"Кислород равен 25%! Тест провален.")
        finally:
            await context.close()
            await browser.close()
    return current_oxygen


async def negative_test_nonexistent_article():
    """Негативный тест: поиск несуществующей статьи"""
    print("\n🔹 [Негативный тест] Проверка несуществующей статьи...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=300)
        context = await browser.new_context(locale="ru-RU")
        page = await context.new_page()
        try:
            print("  Шаг: Открываем главную страницу Википедии")
            await page.goto("https://ru.wikipedia.org/")
            print("  Шаг: Вводим несуществующую статью и нажимаем Enter")
            await page.fill("input[name='search']", "Планета Земля-404")
            await page.keyboard.press("Enter")
            await page.wait_for_selector("#mw-content-text")
            await asyncio.sleep(0.5)

            text = await page.text_content("#mw-content-text")
            if not re.search(r"не существует|страницы с таким названием нет", text, re.IGNORECASE):
                raise AssertionError("Сообщение об отсутствии статьи не найдено!")
        finally:
            await context.close()
            await browser.close()


async def main():
    results = await asyncio.gather(
        positive_test_all_gases(),
        negative_test_oxygen_not_25(),
        negative_test_nonexistent_article(),
        return_exceptions=True
    )

    print("\n🧩 Все тесты завершены.\n")
    for i, res in enumerate(results, start=1):
        if isinstance(res, Exception):
            print(f"❌ Тест {i} завершился с ошибкой: {res}")
        else:
            print(f"✅ Тест {i} выполнен успешно. Результат: {res}")


if __name__ == "__main__":
    asyncio.run(main())
