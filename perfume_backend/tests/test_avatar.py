from app.models import UserProfile, ProfileAvatar

def test_public_avatars(client, normal_user, user_headers, db):
    # Setup profile first
    profile = UserProfile(
        user_id=normal_user.id,
        full_name="Jane Doe"
    )
    db.add(profile)
    
    # Setup active and inactive avatars in DB
    avatar_female = ProfileAvatar(gender="female", image_url="http://female.png", is_active=True)
    db.add(avatar_female)
    db.commit()

    # Get available avatars
    response = client.get("/avatars/?gender=female", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["image_url"] == "http://female.png"

    # Select avatar
    response = client.post(f"/avatars/select/{avatar_female.id}", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Avatar selected successfully"
    assert response.json()["avatar_url"] == "http://female.png"

    # Verify profile image URL is updated
    db.refresh(profile)
    assert profile.profile_image_url == "http://female.png"

    # Try selecting non-existent avatar
    response = client.post("/avatars/select/999", headers=user_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Avatar not found"
