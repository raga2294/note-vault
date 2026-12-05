# Soft delete -Notes API

# design decisions
-soft delete is implemented using a nullable 'deleted_at' column in Notes Trash 
-NULL - means note is active
-a Timestamp means note is in trash 
-deleteing a note updates 'deleted_at' instead of removing the database row
-restoring a note sets 'deleted_at' back to null 
-permanent deletion removes the notes from the database
-all operations are restricted to the authorized user 

## endpoints
DELETE '/notes/{id}' - soft delete a note
GET '/notes/trash' - list deleted notes
POST '/notes/{id}/restore' - restore a note
DELETE '/notes/{id}/permanent' - permanently delete a trashedd note 
DELETE '/notes/trash' - empty the trash

## Relationship Leak Points
-Deleted notes may still appear through relationships like 'User.notes' & 'Tag.notes' because they can load relationships without checking 'deleted_at'
-To prevent this, relationship queries has to filter for 'deleted_at is NULL' when only active notes are requested

## testing
it should be tested for 
-deletion
-restoration
-permanent deletion
-trash listing
-emptying trash 
-user level data isolation
