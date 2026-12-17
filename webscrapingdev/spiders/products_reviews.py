import scrapy
from scrapy_playwright.page import PageMethod
from webscrapingdev.items import ProductItem, VariantItem, FeaturesItem, PackageInfoItem, ReviewItem
from scrapy.loader import ItemLoader
from urllib.parse import urlparse
import os


class ProductsReviewsSpider(scrapy.Spider):
    name = "products_reviews"
    allowed_domains = ["web-scraping.dev"]

    async def start(self):
        os.makedirs("logs", exist_ok=True)
        with open("input/products.txt", "r", encoding="utf-8") as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]

        for url in urls:
            parts = urlparse(url)
            if parts.scheme not in ("http", "https") or parts.hostname != "web-scraping.dev":
                self.logger.error(f"Invalid URL, skipped: {url}")
                continue
            yield scrapy.Request(
                url,
                meta=dict(
                    playwright=True,
                    playwright_page_methods=[
                        PageMethod("wait_for_selector", "div.card-body"),
                        PageMethod("evaluate", """
                            () => new Promise(resolve => {
                                let misses = 0;
                                const interval_id = setInterval(() => {
                                    const button = document.querySelector("button#load-more-reviews");
                                    if (button) {
                                        misses = 0;
                                        button.scrollIntoView();
                                        button.click();
                                    } else if (++misses >= 10) {
                                        clearInterval(interval_id);
                                        resolve();
                                    }
                                }, 1500);
                            })
                        """),
                        PageMethod("wait_for_selector", "button#load-more-reviews", state="detached")
                    ],
                ),
                callback=self.parse,
                errback=self.errback, # type: ignore
                )

    def parse(self, response):
        url = response.url
        print(f"[+] Processing: {url}")

        l = ItemLoader(item=ProductItem(), response=response)
        l.add_value("product_url", url)
        l.add_xpath("name", ".//h3[contains(@class, 'card-title') and contains(@class, 'product-title') and contains(@class, 'mb-3')]/text()")
        l.add_xpath("description", ".//p[@class='product-description']/text()")
        l.add_xpath("price", "//span[contains(@class, 'product-price') and contains(@class, 'mt-5') and contains(@class, 'fs-1')]/text()")
        l.add_xpath("original_price", ".//span[@class='product-price-full']/text()")
        yield l.load_item()

        for v in response.xpath(".//div[contains(@class, 'list-group') and contains(@class, 'variants')]"):
            for a in v.xpath(".//a[contains(@class, 'variant') and contains(@class, 'list-group-item') and contains(@class, 'list-group-item-action')]"):
                l = ItemLoader(item=VariantItem(), response=response)
                l.add_value("product_url", url)
                l.add_value("name", a.xpath("string(.)").get())
                yield l.load_item()

        for f in response.xpath(".//table[contains(@class, 'table') and contains(@class, 'table-striped') and contains(@class, 'table-product')]"):
            labels = f.xpath(".//td[@class='feature-label']/text()").getall()
            values = f.xpath(".//td[@class='feature-value']/text()").getall()
            for label, value in zip(labels, values):
                l = ItemLoader(item=FeaturesItem(), response=response)
                l.add_value("product_url", url)
                l.add_value("name", label)
                l.add_value("value", value)
                yield l.load_item()

        for fila in response.xpath(".//table[contains(@class, 'table-product')][preceding-sibling::*[1][self::h3]]//tbody/tr"):
            celdas = fila.xpath("./td")
            if len(celdas) < 5:
                continue
            l = ItemLoader(item=PackageInfoItem(), response=response)
            l.add_value("product_url", url)
            l.add_value("version", celdas[0].xpath("string(.)").get())
            l.add_value("package_weight", celdas[1].xpath("string(.)").get())
            l.add_value("package_dimension", celdas[2].xpath("string(.)").get())
            l.add_value("variants", celdas[3].xpath("string(.)").get())
            l.add_value("delivery_type", celdas[4].xpath("string(.)").get())
            yield l.load_item()

        for r in response.xpath(".//div[contains(concat(' ', normalize-space(@class), ' '), ' col-md-6 ')]/div[@id='reviews']/div[contains(concat(' ', normalize-space(@class), ' '), ' review ')]"):
            estrellas = r.xpath(".//svg[contains(@width, '20px') and contains(@height, '20px')]")
            l = ItemLoader(item=ReviewItem(), selector=r, response=response)
            l.add_value("product_url", url)
            l.add_xpath("date", ".//span/text()")
            l.add_value("rating", len(estrellas))
            l.add_xpath("text", ".//p/text()")
            yield l.load_item()

        print(f"[+] Done: {url}")

    def errback(self, failure):
        self.logger.error(f"Request falló: {failure.request.url} - {failure.value}")

    def closed(self, reason):
        stats = self.crawler.stats.get_stats()
        print(f"[+] Finished: {reason}")
        print(f"[+] Items: {stats.get('item_scraped_count', 0)}")
        print(f"[+] Errors: {stats.get('log_count/ERROR', 0)} (see logs/scraper.log)")