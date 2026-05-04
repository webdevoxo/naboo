# Bulk Entry Application - Complete Documentation

## Overview
The Bulk Entry application allows users to log their work time across multiple jobs in a single weekly/period-based interface. It replaces the need for individual daily time entry by providing a consolidated view where users can enter time for an entire week at once.

**Purpose**: Streamline time tracking by allowing bulk time entry across multiple jobs and categories in one session.

---

## 1. Application Architecture

### Routes
- **GET** `/bulk/` - Display the bulk entry form
- **POST** `/bulk/save/` - Save all time entries (AJAX endpoint)

### Authentication
- Both routes require authentication
- Redirects to login page if user not authenticated

---

## 2. Database Schema

### Tables Used

#### `joblogs` (Main time entry table)
```sql
CREATE TABLE joblogs (
    idx VARCHAR(255) PRIMARY KEY,          -- Unique identifier (MD5 hash)
    deptid INT,                            -- Foreign key to depts table
    costcat VARCHAR(100),                  -- Cost category (e.g., "01:Follow-up")
    client VARCHAR(255),                   -- Client name
    project VARCHAR(255),                  -- Project name
    number VARCHAR(100),                   -- Job number
    description TEXT,                      -- Job title/description
    user VARCHAR(100),                     -- Username
    start DATETIME,                        -- Start datetime (format: YYYY-MM-DD HH:MM:SS)
    end_date DATETIME,                     -- End datetime
    bt VARCHAR(10),                        -- Billable time (format: HH:MM)
    hours DECIMAL(10,2),                   -- Hours in decimal (calculated from bt)
    comment TEXT,                          -- User comment
    flowr_job_id INT                       -- Foreign key to external flowr system
);
```

#### `depts` (Departments)
```sql
CREATE TABLE depts (
    id INT PRIMARY KEY AUTO_INCREMENT,
    deptid INT UNIQUE,                     -- Department ID
    name VARCHAR(100),                     -- Department name
    is_active TINYINT(1) DEFAULT 1        -- Active flag
);
```

#### `deptusers` (User-Department mapping)
```sql
CREATE TABLE deptusers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user VARCHAR(100),                     -- Username
    deptid INT,                            -- Foreign key to depts
    FOREIGN KEY (deptid) REFERENCES depts(deptid)
);
```

#### `clients`
```sql
CREATE TABLE clients (
    id INT PRIMARY KEY AUTO_INCREMENT,
    client VARCHAR(255) UNIQUE,            -- Client name
    active TINYINT(1) DEFAULT 1           -- Active flag
);
```

#### `costcats` (Cost categories)
```sql
CREATE TABLE costcats (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100),                     -- Category name (format: "XX:Description")
    code VARCHAR(10),                      -- Category code (e.g., "01")
    deptid INT,                            -- Foreign key to depts
    active TINYINT(1) DEFAULT 1,          -- Active flag
    FOREIGN KEY (deptid) REFERENCES depts(deptid)
);
```

#### `jobs` (Local jobs table - supplementary data)
```sql
CREATE TABLE jobs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    number VARCHAR(100),                   -- Job number
    code_affaire VARCHAR(100),            -- Business code
    flowr_job_id INT,                     -- Link to external flowr system
    deptid INT                            -- Foreign key to depts
);
```

#### `user_mapping` (Maps local users to external flowr system)
```sql
CREATE TABLE user_mapping (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,                          -- Local user ID
    flowr_user_id INT                     -- External flowr system user ID
);
```

### External Database: `flowr_db` (Read-only access)
```sql
-- External job management system
CREATE TABLE job (
    id INT PRIMARY KEY,
    job_number VARCHAR(100),
    name VARCHAR(255),                    -- Job title
    client_id INT,
    project_id INT,
    creator INT,                          -- User who created the job
    state TINYINT,                        -- 1 = active
    status VARCHAR(100)                   -- Job status flags
);

CREATE TABLE client (
    id INT PRIMARY KEY,
    name VARCHAR(255),
    active TINYINT(1)
);

CREATE TABLE project (
    id INT PRIMARY KEY,
    name VARCHAR(255)
);
```

---

## 3. Page Structure

The bulk entry interface consists of 4 main sections:

### Header Section
- Display current username
- Title: "Saisie des Temps - Bulk Entry"

### Period Selection
- **Start Date**: Date picker (required)
- **End Date**: Date picker (required)
- **Business Rule**: All entries are saved with the END date as the log date
- Default time range: 07:00:00 to 16:00:00

### Section 1: "Mes Jobs (RDP/Owner)"
**Purpose**: Jobs where the current user is the project manager/owner

**Display**:
- Read-only table showing jobs from external `flowr_db`
- Columns:
  - Client (25% width)
  - Title (30% width)
  - Cost Category dropdown (20% width) - **Required if time entered**
  - Time dropdown (2% width) - 15-minute increments from 00:00 to 08:00
  - Comments text field (23% width)

**Data Source**:
```sql
-- From flowr_db
SELECT 
    j.id as flowr_job_id,
    j.job_number,
    j.name as title,
    c.name as client,
    p.name as project,
    j.creator,
    j.state,
    j.status
FROM job j
LEFT JOIN client c ON j.client_id = c.id
LEFT JOIN project p ON j.project_id = p.id
WHERE j.state = 1 
  AND j.creator = :current_user_flowr_id
  AND (j.status NOT LIKE '%archived%' OR j.status IS NULL)
  AND (j.status NOT LIKE '%cancel%' OR j.status IS NULL)
  AND (j.status NOT LIKE '%a archiver%' OR j.status IS NULL)
  AND NOT (j.status LIKE '%invoiced%' AND j.status NOT LIKE '%partially%')
  AND (c.active = 1 OR c.active IS NULL)
ORDER BY c.name, j.job_number
```

**Pre-selection**: Cost category defaults to "01:Follow-up" if available

### Section 2: "Autres Jobs (Contributeur)"
**Purpose**: Add time to jobs where user is a contributor (not owner)

**Display**:
- Dynamic table with "Add Job" button
- Columns:
  - Client dropdown (25% width) - cascade to Job
  - Job dropdown (30% width) - populated based on selected client
  - Cost Category dropdown (20% width)
  - Time dropdown (2% width)
  - Comments text field (18% width)
  - Delete button (5% width)

**Features**:
- Click "+ Ajouter un job" to add new rows
- Client selection triggers AJAX load of jobs
- Each row can be deleted
- Rows are numbered internally for tracking

### Section 3: "Temps Administratifs"
**Purpose**: Log administrative/non-project time

**Display**:
- Department: "NF" (read-only, locked)
- Dynamic table with "Add Line" button
- Columns:
  - Cost Category dropdown (47% width)
  - Time dropdown (2% width)
  - Comments text field (46% width)
  - Delete button (5% width)

**Default Lines**: Auto-create 4 lines with pre-selected categories:
1. "01:Reunion"
2. "05:Formation"
3. "03:Admin"
4. "07:Absence"

**Special Rules**:
- Always uses "NF" department
- Client set to: `NF_GENERIQUE`
- Job number set to: `JOB_NF`
- Project: empty string
- flowr_job_id: NULL

### Total Hours Display
- **Real-time calculation** as user enters time
- Display: "Total actuel: X.XX heures"
- Display: "Restant: X.XX heures" (40 - total)
- **Validation**: Total cannot exceed 40 hours per week
- Alert turns red if > 40 hours

---

## 4. Business Logic & Validation

### Time Increments
- All time dropdowns: 15-minute increments
- Range: 00:00 to 08:00 (8 hours max per entry)
- Format: `HH:MM`

### Save Validation Rules
1. **Dates Required**: Start and end dates must be selected
2. **Hours Limit**: Total time across all 3 sections cannot exceed 40 hours
3. **Minimum Entry**: At least one line with time > 00:00 must exist
4. **Cost Category Required**: If time is entered for a job, cost category must be selected
5. **Section 2 Complete**: Client, Job, Category, and Time all required if row exists

### Unique ID Generation
For each joblog entry:
```php
// Generate unique MD5 hash
$unique_string = "{$username}_{$end_date}_{$job_number}_{$timestamp}";
$idx = md5($unique_string);
```

### Hours Calculation
```php
// Convert HH:MM to decimal hours
function timeToDecimal($time_string) {
    [$hours, $minutes] = explode(':', $time_string);
    return $hours + ($minutes / 60);
}
```

### Date/Time Storage Format
- **User selects**: Start date, End date
- **System saves**: All entries use END date
- **Start time**: `{end_date} 07:00:00`
- **End time**: `{end_date} 16:00:00`
- **Example**: End date = 2025-12-25
  - start = "2025-12-25 07:00:00"
  - end_date = "2025-12-25 16:00:00"

---

## 5. AJAX Endpoints

### GET: Load Cost Categories for Department
**Endpoint**: `/logsaver/get_cost_cats/` (POST)
**Parameters**:
```json
{
    "dept": "department_id",
    "csrfmiddlewaretoken": "token"
}
```
**Returns**: HTML `<option>` elements

### GET: Load Jobs for Client
**Endpoint**: `/logsaver/get_jobs/` (POST)
**Parameters**:
```json
{
    "client": "client_name",
    "project": "",
    "show_title": "true",
    "csrfmiddlewaretoken": "token"
}
```
**Returns**: HTML `<option>` elements with `data-title` and `data-client` attributes

### POST: Save All Entries
**Endpoint**: `/bulk/save/` (POST)
**Request Body**:
```json
{
    "start_date": "2025-12-20",
    "end_date": "2025-12-25",
    "section1_lines": [
        {
            "flowr_job_id": 123,
            "job_number": "JOB001",
            "client": "Client A",
            "title": "Website Redesign",
            "project": "",
            "costcat": "01:Follow-up",
            "time": "02:30",
            "comment": "Meeting notes"
        }
    ],
    "section2_lines": [
        {
            "client": "Client B",
            "job_number": "JOB002",
            "title": "Mobile App",
            "project": "",
            "costcat": "03:Development",
            "time": "04:00",
            "comment": "Backend API",
            "flowr_job_id": null
        }
    ],
    "section3_lines": [
        {
            "costcat": "01:Reunion",
            "time": "01:00",
            "comment": "Team standup"
        }
    ]
}
```

**Response - Success**:
```json
{
    "success": true,
    "count": 15,
    "message": "15 entrée(s) sauvegardée(s) avec succès"
}
```

**Response - Partial Success**:
```json
{
    "success": true,
    "count": 12,
    "errors": [
        "Erreur Section 1 job JOB001: Error details",
        "Erreur Section 2 job JOB003: Error details"
    ],
    "message": "12 entrée(s) sauvegardée(s) avec 2 erreur(s)"
}
```

**Response - Error**:
```json
{
    "success": false,
    "error": "Aucun département trouvé pour cet utilisateur"
}
```

---

## 6. Save Process Flow

### Step 1: Validation
```
1. Check dates are provided
2. Parse JSON body
3. Validate user has department assigned
4. Calculate total hours across all sections
5. Validate total <= 40 hours
6. Validate at least one line with time > 00:00
```

### Step 2: Process Section 1 (Owner Jobs)
```php
foreach ($section1_lines as $job_line) {
    // Skip if no time or no category
    if ($job_line['time'] === '00:00' || empty($job_line['costcat'])) {
        continue;
    }
    
    // Generate unique ID
    $idx = md5("{$username}_{$end_date}_{$job_line['job_number']}_" . microtime(true));
    
    // Insert joblog
    DB::table('joblogs')->insert([
        'idx' => $idx,
        'deptid' => $user_dept_id,
        'costcat' => $job_line['costcat'],
        'client' => $job_line['client'],
        'project' => $job_line['project'] ?? '',
        'number' => $job_line['job_number'],
        'description' => $job_line['title'],
        'user' => $username,
        'start' => "{$end_date} 07:00:00",
        'end_date' => "{$end_date} 16:00:00",
        'bt' => $job_line['time'],
        'hours' => timeToDecimal($job_line['time']),
        'comment' => $job_line['comment'] ?? '',
        'flowr_job_id' => $job_line['flowr_job_id']
    ]);
}
```

### Step 3: Process Section 2 (Contributor Jobs)
Same as Section 1, but:
- `flowr_job_id` is typically NULL
- All fields must be present (client, job_number, costcat, time)

### Step 4: Process Section 3 (Admin Time)
```php
$nf_dept = DB::table('depts')->where('name', 'NF')->first();

foreach ($section3_lines as $admin_line) {
    if ($admin_line['time'] === '00:00' || empty($admin_line['costcat'])) {
        continue;
    }
    
    $idx = md5("{$username}_{$end_date}_{$admin_line['costcat']}_" . microtime(true));
    
    DB::table('joblogs')->insert([
        'idx' => $idx,
        'deptid' => $nf_dept->id,
        'costcat' => $admin_line['costcat'],
        'client' => 'NF_GENERIQUE',
        'project' => '',
        'number' => 'JOB_NF',
        'description' => '',
        'user' => $username,
        'start' => "{$end_date} 07:00:00",
        'end_date' => "{$end_date} 16:00:00",
        'bt' => $admin_line['time'],
        'hours' => timeToDecimal($admin_line['time']),
        'comment' => $admin_line['comment'] ?? '',
        'flowr_job_id' => null
    ]);
}
```

### Step 5: Return Response
- Count successful saves
- Collect any errors
- Return JSON response

---

## 7. Frontend JavaScript Behavior

### On Page Load
1. Find NF department ID from template context
2. Load cost categories for user's departments (Section 1)
3. Pre-populate Section 1 with "01:Follow-up" if available
4. Load cost categories for NF department (Section 3)
5. Create 4 default admin lines with pre-selected categories
6. Attach event listeners

### Real-time Total Calculation
```javascript
// Triggered on any time dropdown change
function calculateTotalHours() {
    let total = 0;
    
    // Section 1
    $('.time-input-job').each(function() {
        total += timeToDecimal($(this).val());
    });
    
    // Section 2
    $('.time-input-other-job').each(function() {
        total += timeToDecimal($(this).val());
    });
    
    // Section 3
    $('.time-input').each(function() {
        total += timeToDecimal($(this).val());
    });
    
    $('#total_hours').text(total.toFixed(2));
    $('#remaining_hours').text(Math.max(0, 40 - total).toFixed(2));
    
    // Visual alert if over 40 hours
    if (total > 40) {
        $('#total_hours').parent().addClass('alert-danger');
    }
}
```

### Add Other Job Line (Section 2)
```javascript
function addOtherJobLine() {
    lineId++;
    
    // Create new row HTML with:
    // - Client dropdown
    // - Job dropdown (empty initially)
    // - Cost category dropdown
    // - Time dropdown
    // - Comment field
    // - Delete button
    
    // Attach cascade: client change -> load jobs
    $('#client_' + lineId).on('change', function() {
        loadJobsForClient(lineId, $(this).val());
    });
}
```

### Save Button Click
```javascript
$('#save_all_btn').on('click', function() {
    // 1. Validate dates
    if (!start_date || !end_date) {
        alert('Dates required');
        return;
    }
    
    // 2. Calculate and validate total
    if (total > 40) {
        alert('Total exceeds 40 hours');
        return;
    }
    
    if (total === 0) {
        alert('No time entered');
        return;
    }
    
    // 3. Collect data from all 3 sections
    // 4. Send AJAX POST request
    // 5. On success: disable all fields, change button to "ENREGISTRÉ"
    // 6. On error: show alert with error message
});
```

---

## 8. Security Considerations

### CSRF Protection
- All POST requests must include CSRF token
- Laravel: Use `@csrf` blade directive or `csrf_token()` helper

### Authentication
- All routes protected by authentication middleware
- User identity verified before any database operations

### Input Validation
- Server-side validation of all inputs
- Sanitize user comments before storage
- Validate time format (HH:MM)
- Validate date format (YYYY-MM-DD)
- Ensure flowr_job_id is integer or null

### SQL Injection Prevention
- Use parameterized queries/ORM
- Never concatenate user input into SQL

---

## 9. Laravel Implementation Notes

### Models Required
```php
// App\Models\Joblog.php
class Joblog extends Model {
    protected $table = 'joblogs';
    public $incrementing = false;  // idx is not auto-increment
    protected $primaryKey = 'idx';
    protected $keyType = 'string';
    public $timestamps = false;
}

// App\Models\Dept.php
class Dept extends Model {
    protected $table = 'depts';
}

// App\Models\Deptuser.php
class Deptuser extends Model {
    protected $table = 'deptusers';
}

// App\Models\Client.php
class Client extends Model {
    protected $table = 'clients';
}

// App\Models\Costcat.php
class Costcat extends Model {
    protected $table = 'costcats';
}

// App\Models\Job.php
class Job extends Model {
    protected $table = 'jobs';
}

// App\Models\UserMapping.php
class UserMapping extends Model {
    protected $table = 'user_mapping';
}
```

### Routes (web.php)
```php
Route::middleware(['auth'])->group(function () {
    Route::get('/bulk', [BulkEntryController::class, 'index'])->name('bulk.index');
    Route::post('/bulk/save', [BulkEntryController::class, 'save'])->name('bulk.save');
});
```

### Controller Structure
```php
class BulkEntryController extends Controller {
    public function index() {
        // Get user departments
        // Get active clients
        // Get cost categories for user departments
        // Get flowr_user_id from user_mapping
        // Query flowr_db for user's jobs
        // Enrich with naboo data
        // Return view with context
    }
    
    public function save(Request $request) {
        // Validate request
        // Process section1_lines
        // Process section2_lines
        // Process section3_lines
        // Return JSON response
    }
}
```

### External Database Connection (config/database.php)
```php
'connections' => [
    'mysql' => [...],  // Main database
    
    'flowr_db' => [
        'driver' => 'mysql',
        'host' => env('FLOWR_DB_HOST'),
        'port' => env('FLOWR_DB_PORT'),
        'database' => env('FLOWR_DB_NAME'),
        'username' => env('FLOWR_DB_USER'),
        'password' => env('FLOWR_DB_PASSWORD'),
    ],
],
```

### Blade Template Structure
```
resources/views/bulk_entry/index.blade.php
├── Header section
├── Period selection (date inputs)
├── Section 1: My Jobs table (server-rendered)
├── Section 2: Other Jobs table (dynamic)
├── Section 3: Admin time table (dynamic)
└── JavaScript for interactions
```

---

## 10. Testing Checklist

### Functional Tests
- [ ] Load page displays user's owned jobs correctly
- [ ] Cost categories populate correctly for each section
- [ ] Time dropdowns show 15-minute increments
- [ ] Total hours calculate in real-time
- [ ] Validation prevents saving without dates
- [ ] Validation prevents saving > 40 hours
- [ ] Section 2: Client selection cascades to jobs
- [ ] Section 2: Add/delete rows works
- [ ] Section 3: Default 4 rows created with pre-selected categories
- [ ] Section 3: Add/delete rows works
- [ ] Save successfully creates joblog entries
- [ ] Save with errors returns partial success message
- [ ] Form disables after successful save

### Edge Cases
- [ ] User has no departments
- [ ] User has no flowr_user_id mapping
- [ ] User has no active jobs
- [ ] External flowr_db connection fails
- [ ] Duplicate job number in same save
- [ ] Comments with special characters
- [ ] Very long comments (test field limits)
- [ ] NF department doesn't exist (fallback)

### Security Tests
- [ ] Unauthenticated access redirects to login
- [ ] CSRF token required for POST
- [ ] SQL injection attempts blocked
- [ ] User cannot save to other user's name

---

## 11. Key Differences from Standard Time Entry

| Feature | Standard Entry | Bulk Entry |
|---------|---------------|------------|
| Scope | Single day | Week/period |
| Jobs | One at a time | Multiple simultaneously |
| Date | Per entry | All use end date |
| Admin time | Separate form | Integrated Section 3 |
| Categories | Selected per job | Pre-selected defaults |
| Validation | Per save | All at once (40h limit) |

---

## 12. Future Enhancements

### Potential Improvements
1. **Auto-save draft**: Store form state in localStorage
2. **Copy from previous week**: Pre-populate with last week's entries
3. **Favorites**: Save frequently-used jobs/categories
4. **Weekly summary**: Show breakdown by client/category
5. **Validation warnings**: Warn if unusual patterns (e.g., 8h admin time)
6. **Export**: Download time entries as CSV/Excel
7. **Mobile responsive**: Optimize for tablet/phone entry

---

## Contact & Support
For questions about implementation, contact the development team or refer to the Django source code at:
- Views: `naboo/bulk_entry/views.py`
- Template: `naboo/bulk_entry/templates/bulk_entry/index.html`
- URLs: `naboo/bulk_entry/urls.py`

