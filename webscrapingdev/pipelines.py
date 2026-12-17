import datetime
import psycopg2


class PostgresPipeline:

    def open_spider(self, spider):
        self.conn = psycopg2.connect(
            host=spider.settings.get("PG_HOST"),
            port=spider.settings.get("PG_PORT"),
            user=spider.settings.get("PG_USER"),
            password=spider.settings.get("PG_PASSWORD"),
            dbname=spider.settings.get("PG_DB"),
        )
        self.cur = self.conn.cursor()
        self._create_tables()
        self.conn.commit()

    def close_spider(self, spider):
        self.cur.close()
        self.conn.close()

    def _create_tables(self):
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_url     TEXT PRIMARY KEY,
                name            TEXT,
                description     TEXT,
                current_price   NUMERIC,
                previous_price  NUMERIC
            )
        """)
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                review_id       SERIAL PRIMARY KEY,
                product_url     TEXT REFERENCES products(product_url) ON DELETE CASCADE,
                rating          INTEGER,
                review_text     TEXT,
                review_date     DATE
            )
        """)
        self.cur.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS reviews_unique_idx
            ON reviews (product_url, COALESCE(review_date, DATE '1900-01-01'), review_text)
        """)
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS product_features (
                feature_id      SERIAL PRIMARY KEY,
                product_url     TEXT REFERENCES products(product_url) ON DELETE CASCADE,
                feature         TEXT,
                value           TEXT,
                UNIQUE (product_url, feature)
            )
        """)
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS product_variants (
                variant_id      SERIAL PRIMARY KEY,
                product_url     TEXT REFERENCES products(product_url) ON DELETE CASCADE,
                variant         TEXT,
                UNIQUE (product_url, variant)
            )
        """)
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS product_packages (
                package_id         SERIAL PRIMARY KEY,
                product_url        TEXT REFERENCES products(product_url) ON DELETE CASCADE,
                version            TEXT,
                package_weight     TEXT,
                package_dimension  TEXT,
                variants           TEXT,
                delivery_type      TEXT,
                UNIQUE (product_url, version)
            )
        """)

    def process_item(self, item, spider):
        try:
            if item.__class__.__name__ == "ProductItem":
                self.cur.execute(
                    """
                    INSERT INTO products (product_url, name, description, current_price, previous_price)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (product_url) DO UPDATE SET
                        name = EXCLUDED.name,
                        description = EXCLUDED.description,
                        current_price = EXCLUDED.current_price,
                        previous_price = EXCLUDED.previous_price
                    """,
                    (
                        item.get("product_url"),
                        item.get("name"),
                        item.get("description"),
                        item.get("price"),
                        item.get("original_price"),
                    ),
                )
            else:
                self.cur.execute(
                    "INSERT INTO products (product_url) VALUES (%s) ON CONFLICT (product_url) DO NOTHING",
                    (item.get("product_url"),),
                )

                if item.__class__.__name__ == "ReviewItem":
                    self.cur.execute(
                        """
                        INSERT INTO reviews (product_url, rating, review_text, review_date)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT DO NOTHING
                        """,
                        (
                            item.get("product_url"),
                            item.get("rating"),
                            item.get("text"),
                            self._to_date(item.get("date")),
                        ),
                    )

                elif item.__class__.__name__ == "FeaturesItem":
                    self.cur.execute(
                        """
                        INSERT INTO product_features (product_url, feature, value)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (product_url, feature) DO UPDATE SET value = EXCLUDED.value
                        """,
                        (
                            item.get("product_url"),
                            item.get("name"),
                            item.get("value"),
                        ),
                    )

                elif item.__class__.__name__ == "VariantItem":
                    self.cur.execute(
                        """
                        INSERT INTO product_variants (product_url, variant)
                        VALUES (%s, %s)
                        ON CONFLICT (product_url, variant) DO UPDATE SET variant = EXCLUDED.variant
                        """,
                        (
                            item.get("product_url"),
                            item.get("name"),
                        ),
                    )

                elif item.__class__.__name__ == "PackageInfoItem":
                    self.cur.execute(
                        """
                        INSERT INTO product_packages
                            (product_url, version, package_weight, package_dimension, variants, delivery_type)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (product_url, version) DO UPDATE SET
                            package_weight = EXCLUDED.package_weight,
                            package_dimension = EXCLUDED.package_dimension,
                            variants = EXCLUDED.variants,
                            delivery_type = EXCLUDED.delivery_type
                        """,
                        (
                            item.get("product_url"),
                            item.get("version"),
                            item.get("package_weight"),
                            item.get("package_dimension"),
                            item.get("variants"),
                            item.get("delivery_type"),
                        ),
                    )

            self.conn.commit()

        except Exception as e:
            self.conn.rollback()
            spider.logger.error(f"Error insertando item {item}: {e}")

        return item

    def _to_date(self, value):
        if not value:
            return None
        try:
            return datetime.date.fromisoformat(value)
        except ValueError:
            return None