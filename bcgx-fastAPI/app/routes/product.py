"""REST wrapper over ProductService. The same methods are exposed over Graftcode."""
from typing import List

from fastapi import APIRouter, Depends, status

from app.dependency.auth import oauth2_scheme
from app.schemas.product import ProductCreate, ProductOut, ProductsForcastReq, ProductUpdate
from app.services.product_service import ProductService

router = APIRouter(prefix="/products", tags=["Products"])


def _floats(data: dict) -> dict:
    return {k: (float(v) if hasattr(v, "as_tuple") else v) for k, v in data.items()}  # Decimal -> float


@router.post("/", response_model=ProductOut)
def create_product(product: ProductCreate, token: str = Depends(oauth2_scheme)):
    return ProductService.create_product(token, **_floats(product.dict()))


@router.get("/", response_model=List[ProductOut])
def get_all_products(token: str = Depends(oauth2_scheme)):
    return ProductService.list_products(token)


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int, token: str = Depends(oauth2_scheme)):
    return ProductService.get_product(token, product_id)


@router.put("/{product_id}", response_model=ProductOut)
def update_product(product_id: int, updated_data: ProductUpdate, token: str = Depends(oauth2_scheme)):
    return ProductService.update_product(token, product_id, **_floats(updated_data.dict(exclude_unset=True)))


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, token: str = Depends(oauth2_scheme)):
    ProductService.delete_product(token, product_id)
    return None


@router.post("/demand-forcast/", response_model=List[ProductOut])
def demand_forecast(req: ProductsForcastReq, token: str = Depends(oauth2_scheme)):
    return ProductService.demand_forecast(token, req.products_name)
