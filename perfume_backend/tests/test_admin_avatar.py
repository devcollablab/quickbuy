from app.models import ProfileAvatar

def test_admin_avatar_upload_and_list(client, admin_headers, db):
    # Upload avatar
    file_data = {"file": ("male_avatar.jpg", b"avatar-image-data", "image/jpeg")}
    response = client.post(
        "/api/v1/admin/avatars/upload?gender=male",
        files=file_data,
        headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Avatar uploaded successfully"
    assert "mock_image.jpg" in response.json()["image_url"]

    # Verify exists in DB
    avatar_id = response.json()["avatar_id"]
    avatar = db.query(ProfileAvatar).filter(ProfileAvatar.id == avatar_id).first()
    assert avatar is not None
    assert avatar.gender == "male"
    assert avatar.is_active is True

    # List avatars
    response = client.get("/api/v1/admin/avatars/", headers=admin_headers)
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == avatar_id


def test_admin_avatar_toggle_and_delete(client, admin_headers, db):
    # Setup avatar in DB
    avatar = ProfileAvatar(gender="female", image_url="http://female.jpg", is_active=True)
    db.add(avatar)
    db.commit()

    # Toggle avatar active state
    response = client.put(f"/api/v1/admin/avatars/{avatar.id}/toggle", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["is_active"] is False

    db.refresh(avatar)
    assert avatar.is_active is False

    # Delete avatar
    response = client.delete(f"/api/v1/admin/avatars/{avatar.id}", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Avatar deleted"

    # Verify deleted from DB
    assert db.query(ProfileAvatar).filter(ProfileAvatar.id == avatar.id).first() is None
