from app.models import UserProfile, ProfileAvatar

def test_profile_lifecycle(client, normal_user, user_headers, db):
    # 1. Profile not found originally
    response = client.get("/profile/", headers=user_headers)
    assert response.status_code == 404

    # 2. Create profile
    profile_data = {
        "full_name": "John Doe",
        "phone_number": "1234567890",
        "gender": "male",
        "address_line": "123 Main St",
        "city": "Cityville",
        "state": "Stateville",
        "pincode": "123456",
        "country": "Countryville",
        "latitude": 40.7128,
        "longitude": -74.0060
    }
    response = client.post("/profile/", json=profile_data, headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["full_name"] == "John Doe"
    assert data["city"] == "Cityville"

    # Try creating again -> should fail
    response_again = client.post("/profile/", json=profile_data, headers=user_headers)
    assert response_again.status_code == 400
    assert response_again.json()["detail"] == "Profile already exists"

    # 3. Get profile
    response = client.get("/profile/", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["full_name"] == "John Doe"

    # 4. Update profile
    update_data = {
        "full_name": "Johnathan Doe",
        "city": "Metropolis"
    }
    response = client.put("/profile/", json=update_data, headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["full_name"] == "Johnathan Doe"
    assert data["city"] == "Metropolis"
    # Pin code should remain unchanged
    assert data["pincode"] == "123456"


def test_avatar_endpoints(client, normal_user, user_headers, db):
    # Setup profile first
    profile = UserProfile(
        user_id=normal_user.id,
        full_name="John Doe"
    )
    db.add(profile)
    
    # Setup active and inactive avatars in DB
    avatar_male = ProfileAvatar(gender="male", image_url="http://male.png", is_active=True)
    avatar_female = ProfileAvatar(gender="female", image_url="http://female.png", is_active=True)
    avatar_inactive = ProfileAvatar(gender="male", image_url="http://inactive.png", is_active=False)
    
    db.add(avatar_male)
    db.add(avatar_female)
    db.add(avatar_inactive)
    db.commit()

    # Get available male avatars
    response = client.get("/profile/avatars?gender=male", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["image_url"] == "http://male.png"

    # Select avatar
    response = client.post("/profile/select-avatar", json={"avatar_id": avatar_male.id}, headers=user_headers)
    assert response.status_code == 200
    assert response.json() == {"message": "Avatar selected successfully"}

    # Verify profile image URL is updated
    db.refresh(profile)
    assert profile.profile_image_url == "http://male.png"

    # Try selecting inactive/missing avatar
    response = client.post("/profile/select-avatar", json={"avatar_id": avatar_inactive.id}, headers=user_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Avatar not available"
