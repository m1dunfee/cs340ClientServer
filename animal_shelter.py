from typing import Any, Dict, List, Optional
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from bson import ObjectId

class AnimalShelter:
    """CRUD operations for the AAC.animals collection in MongoDB."""

    def __init__(self, USER: str, PASS: str,
                 HOST: str = "nv-desktop-services.apporto.com",
                 PORT: int = 33970,
                 DB: str = "AAC",
                 COL: str = "animals") -> None:
        """
        Initialize the MongoDB client/collection.
        Parameters:
            USER: MongoDB username (e.g., "aacuser")
            PASS: MongoDB password (e.g., "SNHU1234")
            HOST: Hostname of MongoDB server
            PORT: Port number
            DB:   Database name
            COL:  Collection name
        """
        uri = f"mongodb://{USER}:{PASS}@{HOST}:{PORT}"
        self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        # Attempt a ping so failures happen early
        self.client.admin.command("ping")
        self.collection = self.client[DB][COL]

    # ---------- C R E A T E ----------
    def create(self, doc: Dict[str, Any]) -> bool:
        """Insert one document. Return True when acknowledged."""
        if not doc:
            raise ValueError("create: 'doc' is empty")
        try:
            result = self.collection.insert_one(doc)
            return result.acknowledged
        except PyMongoError:
            return False

    # ---------- R E A D ----------
    def read(self, query: Optional[Dict[str, Any]] = None,
             projection: Optional[Dict[str, int]] = None) -> List[Dict[str, Any]]:
        """Return a list of documents that match *query* (or all if None)."""
        try:
            cursor = self.collection.find(query or {}, projection)
            return list(cursor)
        except PyMongoError:
            return []

    # ---------- U P D A T E ----------
    def update(self, query: Dict[str, Any], update_values: Dict[str, Any]) -> int:
        """
        Update a single document that matches *query* using *update_values*.
        Returns the number of documents modified (0 or 1).
        """
        if not query:
            raise ValueError("update: 'query' is empty")
        if not update_values:
            raise ValueError("update: 'update_values' is empty")

        # Convert string _id to ObjectId if needed
        if "_id" in query and isinstance(query["_id"], str):
            try:
                query["_id"] = ObjectId(query["_id"])
            except Exception:
                pass

        try:
            result = self.collection.update_one(query, {"$set": update_values})
            return result.modified_count
        except PyMongoError:
            return 0

    # ---------- D E L E T E ----------
    def delete(self, query: Dict[str, Any]) -> int:
        """Delete a single document that matches *query*. Return deleted_count."""
        if not query:
            raise ValueError("delete: 'query' is empty")
        try:
            result = self.collection.delete_one(query)
            return result.deleted_count
        except PyMongoError:
            return 0

    # ---------- P R O J E C T  T W O  H E L P E R S ----------
    def filter_young_dogs(self, max_weeks: int = 104) -> List[Dict[str, Any]]:
        """Return dogs with age <= max_weeks."""
        return self.read({"animal_type": "Dog", "age_upon_outcome_in_weeks": {"$lte": max_weeks}})

    def filter_by_breeds(self, breeds: List[str], max_weeks: int = 104) -> List[Dict[str, Any]]:
        """Return young dogs matching any of the provided breed substrings (case-insensitive)."""
        if not breeds:
            return []
        breed_regex = [{"breed": {"$regex": b, "$options": "i"}} for b in breeds]
        query = {
            "animal_type": "Dog",
            "age_upon_outcome_in_weeks": {"$lte": max_weeks},
            "$or": breed_regex
        }
        return self.read(query)
