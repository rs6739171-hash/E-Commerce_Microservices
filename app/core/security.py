from fastapi.security import OAuth2PasswordBearer
from fastapi import APIRouter, Depends
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/seller/login")
oauth2_scheme_partner = OAuth2PasswordBearer(tokenUrl="/partner/login")
oauth2_scheme_admin = OAuth2PasswordBearer(tokenUrl="/admin/login")