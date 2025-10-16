from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from datetime import datetime
import uvicorn

app = FastAPI(
    title="User Management API",
    description="Simple REST API for managing users",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models untuk validasi
class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="User's full name")
    email: EmailStr = Field(..., description="User's email address")
    age: Optional[int] = Field(None, ge=0, le=150, description="User's age")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "email": "john@example.com",
                "age": 30
            }
        }

class UserCreate(UserBase):
    pass

class User(UserBase):
    id: int
    created_at: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": 1,
                "name": "John Doe",
                "email": "john@example.com",
                "age": 30,
                "created_at": "2025-10-16T10:30:00"
            }
        }

# In-memory storage
users_db = []
user_id_counter = 1

# Helper function
def find_user_by_id(user_id: int):
    return next((user for user in users_db if user["id"] == user_id), None)

def find_user_by_email(email: str):
    return next((user for user in users_db if user["email"] == email), None)

# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to User Management API",
        "version": "1.0.0",
        "endpoints": {
            "GET /users": "Get all users",
            "GET /users/{id}": "Get user by ID",
            "POST /users": "Create new user",
            "PUT /users/{id}": "Update user",
            "DELETE /users/{id}": "Delete user"
        }
    }

# GET /users - Menampilkan daftar pengguna
@app.get("/users", response_model=List[User], tags=["Users"])
async def get_users(skip: int = 0, limit: int = 100):
    """
    Retrieve all users with pagination support.
    
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100)
    """
    return users_db[skip : skip + limit]

# POST /users - Menambah pengguna baru
@app.post("/users", response_model=User, status_code=status.HTTP_201_CREATED, tags=["Users"])
async def create_user(user: UserCreate):
    """
    Create a new user.
    
    - **name**: User's full name (required)
    - **email**: User's email address (required, must be valid email)
    - **age**: User's age (optional, must be between 0-150)
    """
    global user_id_counter
    
    # Validasi email duplikat
    if find_user_by_email(user.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    new_user = {
        "id": user_id_counter,
        "name": user.name,
        "email": user.email,
        "age": user.age,
        "created_at": datetime.now()
    }
    
    users_db.append(new_user)
    user_id_counter += 1
    
    return new_user

# GET /users/:id - Menampilkan detail pengguna
@app.get("/users/{user_id}", response_model=User, tags=["Users"])
async def get_user(user_id: int):
    """
    Retrieve a specific user by ID.
    
    - **user_id**: The ID of the user to retrieve
    """
    user = find_user_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found"
        )
    
    return user

# PUT /users/:id - Update pengguna
@app.put("/users/{user_id}", response_model=User, tags=["Users"])
async def update_user(user_id: int, user_update: UserCreate):
    """
    Update an existing user.
    
    - **user_id**: The ID of the user to update
    - **name**: New user's full name
    - **email**: New user's email address
    - **age**: New user's age
    """
    user = find_user_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found"
        )
    
    # Validasi email duplikat (kecuali email milik user sendiri)
    existing_user = find_user_by_email(user_update.email)
    if existing_user and existing_user["id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    user["name"] = user_update.name
    user["email"] = user_update.email
    user["age"] = user_update.age
    
    return user

# DELETE /users/:id - Hapus pengguna
@app.delete("/users/{user_id}", status_code=status.HTTP_200_OK, tags=["Users"])
async def delete_user(user_id: int):
    """
    Delete a user by ID.
    
    - **user_id**: The ID of the user to delete
    """
    user = find_user_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found"
        )
    
    users_db.remove(user)
    
    return {
        "message": f"User with ID {user_id} successfully deleted",
        "deleted_user": user
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)