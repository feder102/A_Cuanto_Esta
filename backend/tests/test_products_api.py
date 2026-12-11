"""
Endpoints de productos (/api/v1/products), contra una base SQLite en memoria sembrada en conftest:

    Pedigree 3kg   mascotas   coto $5.000 (oferta, antes $6.000) · carrefour $5.200
    Whiskas 1kg    mascotas   coto $2.000 (SIN stock)
    Leche 1L       lacteos    coto $1.500 · disco $1.600
    Arroz 1kg      alimentos  carrefour $1.300
"""
import uuid


def _names(response):
    return {item["name"].split()[0] for item in response.json()["items"]}


def test_list_products_returns_every_product_with_total(api_client):
    response = api_client.get("/api/v1/products?limit=10")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 4 and len(data["items"]) == 4


def test_list_products_filter_by_category(api_client):
    response = api_client.get("/api/v1/products?category=mascotas")

    assert response.status_code == 200
    assert _names(response) == {"Alimento"}
    assert {item["category"] for item in response.json()["items"]} == {"mascotas"}
    assert response.json()["total"] == 2


def test_search_products_by_text_matches_name_case_insensitively(api_client):
    response = api_client.get("/api/v1/products/search?q=PERRO")

    assert response.status_code == 200
    data = response.json()
    assert [i["name"] for i in data["items"]] == ["Alimento para perros Pedigree 3kg"]
    assert "supermarket_counts" in data and "variation_counts" in data


def test_search_products_without_matches_returns_empty(api_client):
    data = api_client.get("/api/v1/products/search?q=inexistente").json()

    assert data["items"] == [] and data["total"] == 0


def test_search_products_filter_by_supermarkets(api_client):
    response = api_client.get("/api/v1/products/search?q=a&supermarkets=disco")

    assert [i["name"] for i in response.json()["items"]] == ["Leche entera La Serenisima 1L"]


def test_search_products_filter_only_on_sale(api_client):
    response = api_client.get("/api/v1/products/search?q=a&only_on_sale=true")

    assert [i["name"] for i in response.json()["items"]] == ["Alimento para perros Pedigree 3kg"]


def test_search_products_filter_only_in_stock_excludes_out_of_stock(api_client):
    response = api_client.get("/api/v1/products/search?q=alimento&only_in_stock=true")

    names = [i["name"] for i in response.json()["items"]]
    assert "Alimento para gatos Whiskas 1kg" not in names
    assert "Alimento para perros Pedigree 3kg" in names


def test_search_products_sort_by_price(api_client):
    # precio más bajo de cada producto: Arroz $1.300 < Leche $1.500 < Whiskas $2.000 < Pedigree $5.000
    asc = api_client.get("/api/v1/products/search?q=a&sort=price_asc").json()["items"]
    desc = api_client.get("/api/v1/products/search?q=a&sort=price_desc").json()["items"]

    expected = ["Arroz", "Leche", "Alimento para gatos", "Alimento para perros"]
    assert [next(e for e in expected if i["name"].startswith(e)) for i in asc] == expected
    assert [i["id"] for i in desc] == [i["id"] for i in reversed(asc)]


def test_get_product_facets_counts_categories(api_client):
    response = api_client.get("/api/v1/products/facets?q=alimento")

    assert response.status_code == 200
    data = response.json()
    assert data.get("mascotas") == 2


def test_count_products(api_client):
    response = api_client.get("/api/v1/products/count")

    assert response.status_code == 200
    assert response.json()["count"] == 4


def test_get_products_bulk_returns_matching_products_and_ignores_unknown_ids(api_client):
    ids = [api_client.products["perro"], api_client.products["leche"]]  # type: ignore[attr-defined]

    response = api_client.get("/api/v1/products/bulk", params={"ids": ids + [str(uuid.uuid4())]})

    assert response.status_code == 200
    assert {item["id"] for item in response.json()} == set(ids)  # el inexistente se omite en silencio


def test_get_products_bulk_requires_at_least_one_id(api_client):
    assert api_client.get("/api/v1/products/bulk").status_code == 422


def test_get_products_bulk_rejects_more_than_100_ids(api_client):
    ids = [str(uuid.uuid4()) for _ in range(101)]

    assert api_client.get("/api/v1/products/bulk", params={"ids": ids}).status_code == 422


def test_get_product_sitemap_ids(api_client):
    response = api_client.get("/api/v1/products/sitemap-ids")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 4
    assert {d["id"] for d in data} == set(api_client.products.values())  # type: ignore[attr-defined]
    assert all("updated_at" in d for d in data)


def test_get_product_detail_returns_current_prices_per_supermarket(api_client):
    response = api_client.get(f"/api/v1/products/{api_client.products['perro']}")  # type: ignore[attr-defined]

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Alimento para perros Pedigree 3kg"
    assert {p["supermarket"] for p in data["current_prices"]} == {"coto", "carrefour"}
    assert float(data["lowest_price"]) == 5000.0 and float(data["highest_price"]) == 5200.0


def test_get_product_detail_404_for_non_existent(api_client):
    response = api_client.get(f"/api/v1/products/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Producto no encontrado"
