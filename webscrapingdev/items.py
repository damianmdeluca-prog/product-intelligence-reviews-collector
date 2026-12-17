import scrapy
from itemloaders.processors import TakeFirst, MapCompose


def clean_price(value):
    value = value.replace("$", "").replace(",", "").strip()
    return float(value) if value else None

class ProductItem(scrapy.Item):
    product_url = scrapy.Field(
        output_processor=TakeFirst()
    )
    name = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )
    description = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )
    price = scrapy.Field(
        input_processor=MapCompose(clean_price),
        output_processor=TakeFirst()
    )
    original_price = scrapy.Field(
        input_processor=MapCompose(clean_price),
        output_processor=TakeFirst()
    )


class VariantItem(scrapy.Item):
    product_url = scrapy.Field(
        output_processor=TakeFirst()
    )
    name = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )


class FeaturesItem(scrapy.Item):
    product_url = scrapy.Field(
        output_processor=TakeFirst()
    )
    name = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )
    value = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )


class PackageInfoItem(scrapy.Item):
    product_url = scrapy.Field(
        output_processor=TakeFirst()
    )
    version = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )
    package_weight = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )
    package_dimension = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )
    variants = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )
    delivery_type = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst()
    )

class ReviewItem(scrapy.Item):
    product_url = scrapy.Field(
        output_processor=TakeFirst()
    )
    date = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst(),
    )
    rating = scrapy.Field(
        input_processor=MapCompose(int),
        output_processor=TakeFirst(),
    )
    text = scrapy.Field(
        input_processor=MapCompose(str.strip),
        output_processor=TakeFirst(),
    )