// Runs once, only when the MongoDB data volume is empty
// (mounted into /docker-entrypoint-initdb.d).
// Creates the application user with least privilege: readWrite on its own
// database only. The root user is kept for administration and never used by the API.
const databaseName = process.env.MONGODB_DATABASE;
const username = process.env.MONGODB_USERNAME;
const password = process.env.MONGODB_PASSWORD;

if (!databaseName || !username || !password) {
  throw new Error("MONGODB_DATABASE, MONGODB_USERNAME and MONGODB_PASSWORD are required");
}

db.getSiblingDB(databaseName).createUser({
  user: username,
  pwd: password,
  roles: [{ role: "readWrite", db: databaseName }],
});
