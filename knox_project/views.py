from ninja import NinjaAPI

from knox.auth import TokenAuthentication
from knox.urls import router as knox_router

api = NinjaAPI(title="django-knox-ninja test API")
api.add_router("auth/", knox_router)


@api.get("", auth=TokenAuthentication(), url_name="api-root")
def root(request):
    return {"detail": "User is authenticated."}
