from typing import List
from .models import Listing, User
from sqlalchemy import desc


def get_recommended_listings(user_id: int, limit: int = 5) -> List[Listing]:
	user = User.query.get(user_id)
	query = Listing.query.filter_by(is_active=True)
	if user and user.location:
		query = query.filter(Listing.location.ilike(f"%{user.location}%"))
	return query.order_by(desc(Listing.created_at)).limit(limit).all()