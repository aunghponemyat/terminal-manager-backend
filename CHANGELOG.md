## [1.2.0]

### Added
- Custom prefixes to each FastAPI route for better organization.
- Test cases for routes related to terminals to improve test coverage.
- Support for environment variables to configure database connection for MongoDB.
- Coverage reports in tests and pipeline badges for better visibility.
- Server startup configuration to establish the database connection URI.

### Changed
- Modified FastAPI routes to have individual prefixes instead of using the built-in prefix.
- Reorganized routes and removed duplicate routes for improved clarity and performance.
- Updated terminal status datatype in Pydantic model to use enums instead of plain strings.

### Fixed
- Fixed CI configuration formatting to ensure proper pipeline execution.

## [1.1.0] - 2023-03-13

### Added
- Added a static file route to serve firmware and script upgrade files. This route also functions as a file server, making it easier to distribute necessary files to terminals.
- Introduced JSON Patch support for updating terminal data. Users can now apply JSON Patch documents to make targeted updates to terminal information.

## [1.0.0] - 2023-01-31

### Introduction
- Initial release of the FastAPI project.
- Created routes for creating, retrieving, updating, and deleting terminal data.
- Integrated MongoDB as the database to store terminal information.
