# 📘 Tài liệu Cơ sở Dữ liệu: Hệ thống Quản lý Học Bổng

## 📋 Mục lục
1. [Tổng quan Hệ thống](#1-tổng-quan-hệ-thống)
2. [Cấu trúc Bảng Chính](#2-cấu-trúc-bảng-chính)
3. [Ràng buộc & Validation](#3-ràng-buộc--validation)
4. [Chỉ mục & Tối ưu hóa](#4-chỉ-mục--tối-ưu-hóa)
5. [Views](#5-views)
6. [Stored Procedures](#6-stored-procedures)
7. [Functions](#7-functions)
8. [Triggers](#8-triggers)
9. [Dữ liệu Mặc định](#9-dữ-liệu-mặc-định)
10. [Bảo mật & Quyền truy cập](#10-bảo-mật--quyền-truy-cập)
11. [Cron Jobs & Maintenance](#11-cron-jobs--maintenance)
12. [Câu lệnh Sử dụng Mẫu](#12-câu-lệnh-sử-dụng-mẫu)

---

## 1. Tổng quan Hệ thống

### 1.1 Mô tả
Hệ thống quản lý học bổng được thiết kế để hỗ trợ sinh viên tìm kiếm, ứng tuyển và quản lý các cơ hội học bổng. Hệ thống sử dụng mô hình soft-delete để đảm bảo tính toàn vẹn dữ liệu và khả năng khôi phục.

### 1.2 Các chức năng chính
- Quản lý người dùng và phân quyền
- Quản lý thông tin học bổng
- Xử lý đơn ứng tuyển
- Quản lý tài liệu đính kèm
- Hệ thống yêu thích
- Thống kê và báo cáo

### 1.3 Kiến trúc Database
- **Database Engine**: Microsoft SQL Server
- **Mô hình**: Relational Database
- **Chiến lược xóa**: Soft Delete
- **Bảo mật**: Role-based Access Control (RBAC)

---

## 2. Cấu trúc Bảng Chính

### 2.1 Bảng `users`
Lưu trữ thông tin người dùng cơ bản của hệ thống.

```sql
CREATE TABLE users (
    id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    email NVARCHAR(255) NOT NULL UNIQUE,
    password NVARCHAR(255) NOT NULL,
    full_name NVARCHAR(255),
    is_locked BIT DEFAULT 0,
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    deleted_at DATETIME2 NULL
);
```

| Cột         | Kiểu dữ liệu     | Ràng buộc | Mô tả                                      |
|-------------|------------------|-----------|---------------------------------------------|
| id          | UNIQUEIDENTIFIER | PK, NOT NULL | Khóa chính, tự sinh bằng NEWID()          |
| email       | NVARCHAR(255)    | NOT NULL, UNIQUE | Email đăng nhập, có validation           |
| password    | NVARCHAR(255)    | NOT NULL  | Mật khẩu đã mã hóa (bcrypt/hash)          |
| full_name   | NVARCHAR(255)    | NULL      | Tên đầy đủ của người dùng                 |
| is_locked   | BIT              | DEFAULT 0 | Trạng thái khóa tài khoản (0=mở, 1=khóa)  |
| created_at  | DATETIME2        | DEFAULT GETDATE() | Thời gian tạo tài khoản            |
| updated_at  | DATETIME2        | DEFAULT GETDATE() | Thời gian cập nhật cuối (trigger)  |
| deleted_at  | DATETIME2        | NULL      | Thời gian xóa mềm (NULL = chưa xóa)       |

**Ghi chú quan trọng:**
- Mật khẩu phải được mã hóa trước khi lưu vào DB
- Email có validation pattern tại DB level
- Sử dụng soft delete thông qua `deleted_at`

---

### 2.2 Bảng `roles`
Quản lý các vai trò trong hệ thống.

```sql
CREATE TABLE roles (
    id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    name NVARCHAR(50) NOT NULL UNIQUE,
    description NVARCHAR(MAX),
    created_at DATETIME2 DEFAULT GETDATE()
);
```

| Cột         | Kiểu dữ liệu     | Ràng buộc | Mô tả                     |
|-------------|------------------|-----------|----------------------------|
| id          | UNIQUEIDENTIFIER | PK, NOT NULL | Khóa chính               |
| name        | NVARCHAR(50)     | NOT NULL, UNIQUE | Tên vai trò (admin, user, moderator) |
| description | NVARCHAR(MAX)    | NULL      | Mô tả chi tiết vai trò    |
| created_at  | DATETIME2        | DEFAULT GETDATE() | Ngày tạo vai trò |

**Vai trò mặc định:**
- `admin`: Quản trị viên hệ thống
- `user`: Người dùng thông thường
- `moderator`: Người kiểm duyệt nội dung

---

### 2.3 Bảng `user_roles`
Bảng liên kết nhiều-nhiều giữa users và roles.

```sql
CREATE TABLE user_roles (
    user_id UNIQUEIDENTIFIER NOT NULL,
    role_id UNIQUEIDENTIFIER NOT NULL,
    created_at DATETIME2 DEFAULT GETDATE(),
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE
);
```

| Cột       | Kiểu dữ liệu       | Ràng buộc | Mô tả |
|-----------|--------------------|-----------|-------|
| user_id   | UNIQUEIDENTIFIER   | PK, FK → users(id) | ID người dùng |
| role_id   | UNIQUEIDENTIFIER   | PK, FK → roles(id) | ID vai trò |
| created_at| DATETIME2          | DEFAULT GETDATE() | Ngày gán vai trò |

**Lưu ý:**
- Một user có thể có nhiều roles
- Khi xóa user hoặc role, các liên kết sẽ bị xóa theo (CASCADE)

---

### 2.4 Bảng `documents`
Lưu trữ thông tin các tệp đính kèm (CV, bằng cấp, v.v.).

```sql
CREATE TABLE documents (
    id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    user_id UNIQUEIDENTIFIER NOT NULL,
    file_url NVARCHAR(MAX) NOT NULL,
    original_filename NVARCHAR(255) NOT NULL,
    file_size INT NOT NULL,
    content_type NVARCHAR(100),
    uploaded_at DATETIME2 DEFAULT GETDATE(),
    deleted_at DATETIME2 NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

| Cột               | Kiểu dữ liệu       | Ràng buộc | Mô tả |
|-------------------|--------------------|-----------|------|
| id                | UNIQUEIDENTIFIER   | PK, NOT NULL | Khóa chính |
| user_id           | UNIQUEIDENTIFIER   | FK → users(id) | Người sở hữu tệp |
| file_url          | NVARCHAR(MAX)      | NOT NULL | Đường dẫn lưu trữ tệp |
| original_filename | NVARCHAR(255)      | NOT NULL | Tên tệp gốc |
| file_size         | INT                | NOT NULL | Kích thước tệp (bytes) |
| content_type      | NVARCHAR(100)      | NULL | MIME type (application/pdf, image/jpeg) |
| uploaded_at       | DATETIME2          | DEFAULT GETDATE() | Thời gian tải lên |
| deleted_at        | DATETIME2          | NULL | Soft delete timestamp |

**Ghi chú:**
- Hỗ trợ các định dạng: PDF, DOC, DOCX, JPG, PNG
- Giới hạn kích thước tệp: 10MB
- Tệp được lưu trên cloud storage (AWS S3, Azure Blob, v.v.)

---

### 2.5 Bảng `scholarships`
Lưu trữ thông tin chi tiết về các học bổng.

```sql
CREATE TABLE scholarships (
    id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    title NVARCHAR(MAX) NOT NULL,
    description NVARCHAR(MAX),
    location NVARCHAR(MAX),
    country NVARCHAR(100),
    degree NVARCHAR(MAX),
    major NVARCHAR(MAX),
    requirements NVARCHAR(MAX),
    benefits NVARCHAR(MAX),
    application_url NVARCHAR(MAX),
    deadline DATE,
    amount DECIMAL(18,2),
    currency NVARCHAR(10) DEFAULT 'USD',
    provider NVARCHAR(255),
    is_active BIT DEFAULT 1,
    created_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    deleted_at DATETIME2 NULL
);
```

| Cột          | Kiểu dữ liệu     | Ràng buộc | Mô tả |
|---------------|------------------|-----------|-------|
| id            | UNIQUEIDENTIFIER | PK, NOT NULL | Khóa chính |
| title         | NVARCHAR(MAX)    | NOT NULL | Tiêu đề học bổng |
| description   | NVARCHAR(MAX)    | NULL | Mô tả chi tiết học bổng |
| location      | NVARCHAR(MAX)    | NULL | Địa điểm học tập |
| country       | NVARCHAR(100)    | NULL | Quốc gia |
| degree        | NVARCHAR(MAX)    | NULL | Bậc học (Bachelor, Master, PhD) |
| major         | NVARCHAR(MAX)    | NULL | Ngành học |
| requirements  | NVARCHAR(MAX)    | NULL | Yêu cầu ứng tuyển |
| benefits      | NVARCHAR(MAX)    | NULL | Quyền lợi được hưởng |
| application_url | NVARCHAR(MAX)  | NULL | Link ứng tuyển chính thức |
| deadline      | DATE             | NULL | Hạn chót nộp hồ sơ |
| amount        | DECIMAL(18,2)    | NULL | Số tiền học bổng |
| currency      | NVARCHAR(10)     | DEFAULT 'USD' | Đơn vị tiền tệ |
| provider      | NVARCHAR(255)    | NULL | Nhà cung cấp học bổng |
| is_active     | BIT              | DEFAULT 1 | Trạng thái hoạt động |
| created_at    | DATETIME2        | DEFAULT GETDATE() | Ngày tạo |
| updated_at    | DATETIME2        | DEFAULT GETDATE() | Ngày cập nhật |
| deleted_at    | DATETIME2        | NULL | Soft delete |

**Ghi chú:**
- `degree` có thể là: Bachelor, Master, PhD, Certificate
- `currency` hỗ trợ: USD, EUR, GBP, VND
- Khi `is_active = 0`, học bổng sẽ không hiển thị trong tìm kiếm

---

### 2.6 Bảng `favorites`
Lưu trữ danh sách học bổng yêu thích của người dùng.

```sql
CREATE TABLE favorites (
    user_id UNIQUEIDENTIFIER NOT NULL,
    scholarship_id UNIQUEIDENTIFIER NOT NULL,
    created_at DATETIME2 DEFAULT GETDATE(),
    PRIMARY KEY (user_id, scholarship_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (scholarship_id) REFERENCES scholarships(id) ON DELETE CASCADE
);
```

| Cột           | Kiểu dữ liệu     | Ràng buộc | Mô tả |
|----------------|------------------|-----------|-------|
| user_id        | UNIQUEIDENTIFIER | PK, FK → users(id) | ID người dùng |
| scholarship_id | UNIQUEIDENTIFIER | PK, FK → scholarships(id) | ID học bổng |
| created_at     | DATETIME2        | DEFAULT GETDATE() | Ngày thêm vào yêu thích |

**Chức năng:**
- Cho phép người dùng lưu học bổng quan tâm
- Tự động xóa khi user hoặc scholarship bị xóa
- Hỗ trợ truy vấn nhanh danh sách yêu thích

---

### 2.7 Bảng `applications`
Lưu trữ thông tin đơn ứng tuyển học bổng.

```sql
CREATE TABLE applications (
    id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    user_id UNIQUEIDENTIFIER NOT NULL,
    scholarship_id UNIQUEIDENTIFIER NOT NULL,
    document_id UNIQUEIDENTIFIER NULL,
    status NVARCHAR(50) NOT NULL DEFAULT 'pending',
    cover_letter NVARCHAR(MAX),
    additional_notes NVARCHAR(MAX),
    submitted_at DATETIME2 DEFAULT GETDATE(),
    updated_at DATETIME2 DEFAULT GETDATE(),
    deleted_at DATETIME2 NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (scholarship_id) REFERENCES scholarships(id),
    FOREIGN KEY (document_id) REFERENCES documents(id)
);
```

| Cột         | Kiểu dữ liệu     | Ràng buộc | Mô tả |
|-------------|------------------|-----------|------|
| id          | UNIQUEIDENTIFIER | PK, NOT NULL | Khóa chính |
| user_id     | UNIQUEIDENTIFIER | FK → users(id) | Người nộp đơn |
| scholarship_id | UNIQUEIDENTIFIER | FK → scholarships(id) | Học bổng ứng tuyển |
| document_id | UNIQUEIDENTIFIER | FK → documents(id) | Tài liệu đính kèm |
| status      | NVARCHAR(50)     | NOT NULL, DEFAULT 'pending' | Trạng thái đơn |
| cover_letter | NVARCHAR(MAX)   | NULL | Thư xin học bổng |
| additional_notes | NVARCHAR(MAX) | NULL | Ghi chú thêm |
| submitted_at| DATETIME2        | DEFAULT GETDATE() | Ngày nộp đơn |
| updated_at  | DATETIME2        | DEFAULT GETDATE() | Ngày cập nhật |
| deleted_at  | DATETIME2        | NULL | Soft delete |

**Trạng thái đơn ứng tuyển:**
- `pending`: Đang chờ xử lý
- `reviewing`: Đang xem xét
- `accepted`: Được chấp nhận
- `rejected`: Bị từ chối
- `withdrawn`: Đã rút đơn

---

## 3. Ràng buộc & Validation

### 3.1 Email Validation
```sql
ALTER TABLE users
ADD CONSTRAINT CK_users_email_format
CHECK (email LIKE '%@%.%' 
   AND email NOT LIKE '%@%@%' 
   AND LEN(email) >= 5
   AND email NOT LIKE '%..%'
   AND email NOT LIKE '.%'
   AND email NOT LIKE '%.');
```

### 3.2 Application Status Validation
```sql
ALTER TABLE applications
ADD CONSTRAINT CK_applications_status
CHECK (status IN ('pending', 'reviewing', 'accepted', 'rejected', 'withdrawn'));
```

### 3.3 Currency Validation
```sql
ALTER TABLE scholarships
ADD CONSTRAINT CK_scholarships_currency
CHECK (currency IN ('USD', 'EUR', 'GBP', 'VND', 'JPY', 'AUD', 'CAD'));
```

### 3.4 File Size Validation
```sql
ALTER TABLE documents
ADD CONSTRAINT CK_documents_file_size
CHECK (file_size > 0 AND file_size <= 10485760); -- 10MB
```

### 3.5 Deadline Validation
```sql
ALTER TABLE scholarships
ADD CONSTRAINT CK_scholarships_deadline
CHECK (deadline IS NULL OR deadline >= CAST(GETDATE() AS DATE));
```

---

## 4. Chỉ mục & Tối ưu hóa

### 4.1 Chỉ mục cơ bản
```sql
-- Chỉ mục cho tìm kiếm email
CREATE INDEX IX_users_email ON users(email);

-- Chỉ mục cho truy vấn active users
CREATE INDEX IX_users_deleted_at ON users(deleted_at);

-- Chỉ mục cho tìm kiếm học bổng
CREATE INDEX IX_scholarships_title ON scholarships(title);
CREATE INDEX IX_scholarships_country ON scholarships(country);
CREATE INDEX IX_scholarships_degree ON scholarships(degree);
CREATE INDEX IX_scholarships_deadline ON scholarships(deadline);
CREATE INDEX IX_scholarships_active ON scholarships(is_active, deleted_at);

-- Chỉ mục cho applications
CREATE INDEX IX_applications_user_id ON applications(user_id);
CREATE INDEX IX_applications_scholarship_id ON applications(scholarship_id);
CREATE INDEX IX_applications_status ON applications(status);
CREATE INDEX IX_applications_submitted_at ON applications(submitted_at);

-- Chỉ mục cho documents
CREATE INDEX IX_documents_user_id ON documents(user_id);
CREATE INDEX IX_documents_deleted_at ON documents(deleted_at);
```

### 4.2 Chỉ mục tổng hợp
```sql
-- Chỉ mục cho tìm kiếm học bổng nâng cao
CREATE INDEX IX_scholarships_search 
ON scholarships(country, degree, is_active, deleted_at) 
INCLUDE (title, description, deadline);

-- Chỉ mục cho dashboard user
CREATE INDEX IX_applications_user_dashboard
ON applications(user_id, status, deleted_at)
INCLUDE (scholarship_id, submitted_at);
```

---

## 5. Views

### 5.1 Active Records Views
```sql
-- View cho users đang hoạt động
CREATE VIEW active_users AS
SELECT id, email, full_name, is_locked, created_at, updated_at
FROM users 
WHERE deleted_at IS NULL;

-- View cho scholarships đang hoạt động
CREATE VIEW active_scholarships AS
SELECT *
FROM scholarships 
WHERE deleted_at IS NULL AND is_active = 1;

-- View cho applications đang hoạt động
CREATE VIEW active_applications AS
SELECT *
FROM applications 
WHERE deleted_at IS NULL;

-- View cho documents đang hoạt động
CREATE VIEW active_documents AS
SELECT *
FROM documents 
WHERE deleted_at IS NULL;
```

### 5.2 Business Views
```sql
-- View tổng hợp thông tin đơn ứng tuyển
CREATE VIEW application_details AS
SELECT 
    a.id as application_id,
    a.status,
    a.submitted_at,
    u.full_name as user_name,
    u.email as user_email,
    s.title as scholarship_title,
    s.country,
    s.deadline,
    d.original_filename as document_name
FROM active_applications a
JOIN active_users u ON a.user_id = u.id
JOIN active_scholarships s ON a.scholarship_id = s.id
LEFT JOIN active_documents d ON a.document_id = d.id;

-- View thống kê học bổng
CREATE VIEW scholarship_stats AS
SELECT 
    s.id,
    s.title,
    s.country,
    s.deadline,
    COUNT(a.id) as total_applications,
    COUNT(CASE WHEN a.status = 'accepted' THEN 1 END) as accepted_count,
    COUNT(CASE WHEN a.status = 'pending' THEN 1 END) as pending_count
FROM active_scholarships s
LEFT JOIN active_applications a ON s.id = a.scholarship_id
GROUP BY s.id, s.title, s.country, s.deadline;
```

---

## 6. Stored Procedures

### 6.1 Soft Delete Procedures

```sql
-- Xóa mềm user và tất cả dữ liệu liên quan
CREATE PROCEDURE SP_SoftDeleteUserCascade
    @user_id UNIQUEIDENTIFIER,
    @deleted_by UNIQUEIDENTIFIER = NULL
AS
BEGIN
    SET NOCOUNT ON;
    
    DECLARE @current_time DATETIME2 = GETDATE();
    
    BEGIN TRANSACTION;
    
    TRY
        -- Xóa documents của user
        UPDATE documents 
        SET deleted_at = @current_time
        WHERE user_id = @user_id AND deleted_at IS NULL;
        
        -- Xóa applications của user
        UPDATE applications 
        SET deleted_at = @current_time
        WHERE user_id = @user_id AND deleted_at IS NULL;
        
        -- Xóa favorites của user
        DELETE FROM favorites WHERE user_id = @user_id;
        
        -- Xóa user_roles
        DELETE FROM user_roles WHERE user_id = @user_id;
        
        -- Xóa user
        UPDATE users 
        SET deleted_at = @current_time
        WHERE id = @user_id AND deleted_at IS NULL;
        
        COMMIT TRANSACTION;
        
        SELECT 'Success' as Result, 'User và dữ liệu liên quan đã được xóa' as Message;
    END TRY
    BEGIN CATCH
        ROLLBACK TRANSACTION;
        
        SELECT 'Error' as Result, ERROR_MESSAGE() as Message;
    END CATCH
END;

-- Xóa mềm scholarship và applications liên quan
CREATE PROCEDURE SP_SoftDeleteScholarshipCascade
    @scholarship_id UNIQUEIDENTIFIER,
    @deleted_by UNIQUEIDENTIFIER = NULL
AS
BEGIN
    SET NOCOUNT ON;
    
    DECLARE @current_time DATETIME2 = GETDATE();
    
    BEGIN TRANSACTION;
    
    TRY
        -- Xóa applications liên quan
        UPDATE applications 
        SET deleted_at = @current_time
        WHERE scholarship_id = @scholarship_id AND deleted_at IS NULL;
        
        -- Xóa favorites liên quan
        DELETE FROM favorites WHERE scholarship_id = @scholarship_id;
        
        -- Xóa scholarship
        UPDATE scholarships 
        SET deleted_at = @current_time
        WHERE id = @scholarship_id AND deleted_at IS NULL;
        
        COMMIT TRANSACTION;
        
        SELECT 'Success' as Result, 'Scholarship và dữ liệu liên quan đã được xóa' as Message;
    END TRY
    BEGIN CATCH
        ROLLBACK TRANSACTION;
        
        SELECT 'Error' as Result, ERROR_MESSAGE() as Message;
    END CATCH
END;

-- Xóa mềm document
CREATE PROCEDURE SP_SoftDeleteDocument
    @document_id UNIQUEIDENTIFIER
AS
BEGIN
    SET NOCOUNT ON;
    
    UPDATE documents 
    SET deleted_at = GETDATE()
    WHERE id = @document_id AND deleted_at IS NULL;
    
    IF @@ROWCOUNT = 0
        SELECT 'Error' as Result, 'Document không tồn tại hoặc đã bị xóa' as Message;
    ELSE
        SELECT 'Success' as Result, 'Document đã được xóa' as Message;
END;

-- Xóa mềm application
CREATE PROCEDURE SP_SoftDeleteApplication
    @application_id UNIQUEIDENTIFIER
AS
BEGIN
    SET NOCOUNT ON;
    
    UPDATE applications 
    SET deleted_at = GETDATE()
    WHERE id = @application_id AND deleted_at IS NULL;
    
    IF @@ROWCOUNT = 0
        SELECT 'Error' as Result, 'Application không tồn tại hoặc đã bị xóa' as Message;
    ELSE
        SELECT 'Success' as Result, 'Application đã được xóa' as Message;
END;
```

### 6.2 Restore Procedures

```sql
-- Khôi phục user
CREATE PROCEDURE SP_RestoreUser
    @user_id UNIQUEIDENTIFIER
AS
BEGIN
    SET NOCOUNT ON;
    
    UPDATE users 
    SET deleted_at = NULL
    WHERE id = @user_id AND deleted_at IS NOT NULL;
    
    IF @@ROWCOUNT = 0
        SELECT 'Error' as Result, 'User không tồn tại trong thùng rác' as Message;
    ELSE
        SELECT 'Success' as Result, 'User đã được khôi phục' as Message;
END;

-- Khôi phục scholarship
CREATE PROCEDURE SP_RestoreScholarship
    @scholarship_id UNIQUEIDENTIFIER
AS
BEGIN
    SET NOCOUNT ON;
    
    UPDATE scholarships 
    SET deleted_at = NULL
    WHERE id = @scholarship_id AND deleted_at IS NOT NULL;
    
    IF @@ROWCOUNT = 0
        SELECT 'Error' as Result, 'Scholarship không tồn tại trong thùng rác' as Message;
    ELSE
        SELECT 'Success' as Result, 'Scholarship đã được khôi phục' as Message;
END;

-- Khôi phục document
CREATE PROCEDURE SP_RestoreDocument
    @document_id UNIQUEIDENTIFIER
AS
BEGIN
    SET NOCOUNT ON;
    
    UPDATE documents 
    SET deleted_at = NULL
    WHERE id = @document_id AND deleted_at IS NOT NULL;
    
    IF @@ROWCOUNT = 0
        SELECT 'Error' as Result, 'Document không tồn tại trong thùng rác' as Message;
    ELSE
        SELECT 'Success' as Result, 'Document đã được khôi phục' as Message;
END;

-- Khôi phục application
CREATE PROCEDURE SP_RestoreApplication
    @application_id UNIQUEIDENTIFIER
AS
BEGIN
    SET NOCOUNT ON;
    
    UPDATE applications 
    SET deleted_at = NULL
    WHERE id = @application_id AND deleted_at IS NOT NULL;
    
    IF @@ROWCOUNT = 0
        SELECT 'Error' as Result, 'Application không tồn tại trong thùng rác' as Message;
    ELSE
        SELECT 'Success' as Result, 'Application đã được khôi phục' as Message;
END;
```

### 6.3 Cleanup Procedures

```sql
-- Dọn dẹp dữ liệu đã xóa quá 30 ngày
CREATE PROCEDURE SP_CleanupOldDeletedRecords
    @days_threshold INT = 30
AS
BEGIN
    SET NOCOUNT ON;
    
    DECLARE @cutoff_date DATETIME2 = DATEADD(DAY, -@days_threshold, GETDATE());
    DECLARE @deleted_count INT = 0;
    
    BEGIN TRANSACTION;
    
    TRY
        -- Xóa vĩnh viễn users
        DELETE FROM users 
        WHERE deleted_at IS NOT NULL AND deleted_at < @cutoff_date;
        SET @deleted_count = @deleted_count + @@ROWCOUNT;
        
        -- Xóa vĩnh viễn scholarships
        DELETE FROM scholarships 
        WHERE deleted_at IS NOT NULL AND deleted_at < @cutoff_date;
        SET @deleted_count = @deleted_count + @@ROWCOUNT;
        
        -- Xóa vĩnh viễn applications
        DELETE FROM applications 
        WHERE deleted_at IS NOT NULL AND deleted_at < @cutoff_date;
        SET @deleted_count = @deleted_count + @@ROWCOUNT;
        
        -- Xóa vĩnh viễn documents
        DELETE FROM documents 
        WHERE deleted_at IS NOT NULL AND deleted_at < @cutoff_date;
        SET @deleted_count = @deleted_count + @@ROWCOUNT;
        
        COMMIT TRANSACTION;
        
        SELECT 'Success' as Result, 
               CONCAT('Đã xóa vĩnh viễn ', @deleted_count, ' bản ghi') as Message;
    END TRY
    BEGIN CATCH
        ROLLBACK TRANSACTION;
        
        SELECT 'Error' as Result, ERROR_MESSAGE() as Message;
    END CATCH
END;
```

### 6.4 Search Procedures

```sql
-- Tìm kiếm học bổng nâng cao
CREATE PROCEDURE SP_SearchScholarships
    @search_term NVARCHAR(255) = NULL,
    @country NVARCHAR(100) = NULL,
    @degree NVARCHAR(100) = NULL,
    @deadline_from DATE = NULL,
    @deadline_to DATE = NULL,
    @page_number INT = 1,
    @page_size INT = 20
AS
BEGIN
    SET NOCOUNT ON;
    
    DECLARE @offset INT = (@page_number - 1) * @page_size;
    
    WITH SearchResults AS (
        SELECT 
            s.*,
            ROW_NUMBER() OVER (ORDER BY s.created_at DESC) as RowNum
        FROM active_scholarships s
        WHERE 
            (@search_term IS NULL OR 
             s.title LIKE '%' + @search_term + '%' OR
             s.description LIKE '%' + @search_term + '%')
        AND (@country IS NULL OR s.country = @country)
        AND (@degree IS NULL OR s.degree = @degree)
        AND (@deadline_from IS NULL OR s.deadline >= @deadline_from)
        AND (@deadline_to IS NULL OR s.deadline <= @deadline_to)
    )
    SELECT 
        *,
        (SELECT COUNT(*) FROM SearchResults) as TotalCount
    FROM SearchResults
    WHERE RowNum BETWEEN @offset + 1 AND @offset + @page_size
    ORDER BY RowNum;
END;

-- Tìm kiếm users với phân trang
CREATE PROCEDURE SP_SearchUsers
    @search_term NVARCHAR(255) = NULL,
    @role_name NVARCHAR(50) = NULL,
    @is_locked BIT = NULL,
    @page_number INT = 1,
    @page_size INT = 20
AS
BEGIN
    SET NOCOUNT ON;
    
    DECLARE @offset INT = (@page_number - 1) * @page_size;
    
    WITH UserSearch AS (
        SELECT 
            u.*,
            STRING_AGG(r.name, ', ') as roles,
            ROW_NUMBER() OVER (ORDER BY u.created_at DESC) as RowNum
        FROM active_users u
        LEFT JOIN user_roles ur ON u.id = ur.user_id
        LEFT JOIN roles r ON ur.role_id = r.id
        WHERE 
            (@search_term IS NULL OR 
             u.full_name LIKE '%' + @search_term + '%' OR
             u.email LIKE '%' + @search_term + '%')
        AND (@role_name IS NULL OR r.name = @role_name)
        AND (@is_locked IS NULL OR u.is_locked = @is_locked)
        GROUP BY u.id, u.email, u.password, u.full_name, u.is_locked, u.created_at, u.updated_at
    )
    SELECT 
        *,
        (SELECT COUNT(*) FROM UserSearch) as TotalCount
    FROM UserSearch
    WHERE RowNum BETWEEN @offset + 1 AND @offset + @page_size
    ORDER BY RowNum;
END;
```

### 6.5 Application Management Procedures

```sql
-- Cập nhật trạng thái đơn ứng tuyển
CREATE PROCEDURE SP_UpdateApplicationStatus
    @application_id UNIQUEIDENTIFIER,
    @new_status NVARCHAR(50),
    @updated_by UNIQUEIDENTIFIER = NULL
AS
BEGIN
    SET NOCOUNT ON;
    
    -- Kiểm tra trạng thái hợp lệ
    IF @new_status NOT IN ('pending', 'reviewing', 'accepted', 'rejected', 'withdrawn')
    BEGIN
        SELECT 'Error' as Result, 'Trạng thái không hợp lệ' as Message;
        RETURN;
    END
    
    UPDATE applications 
    SET status = @new_status, 
        updated_at = GETDATE()
    WHERE id = @application_id AND deleted_at IS NULL;
    
    IF @@ROWCOUNT = 0
        SELECT 'Error' as Result, 'Application không tồn tại' as Message;
    ELSE
        SELECT 'Success' as Result, 'Cập nhật trạng thái thành công' as Message;
END;

-- Tạo đơn ứng tuyển mới
CREATE PROCEDURE SP_CreateApplication
    @user_id UNIQUEIDENTIFIER,
    @scholarship_id UNIQUEIDENTIFIER,
    @document_id UNIQUEIDENTIFIER = NULL,
    @cover_letter NVARCHAR(MAX) = NULL,
    @additional_notes NVARCHAR(MAX) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    
    -- Kiểm tra user đã ứng tuyển chưa
    IF EXISTS (SELECT 1 FROM active_applications 
               WHERE user_id = @user_id AND scholarship_id = @scholarship_id)
    BEGIN
        SELECT 'Error' as Result, 'Bạn đã ứng tuyển học bổng này rồi' as Message;
        RETURN;
    END
    
    -- Kiểm tra scholarship còn hoạt động
    IF NOT EXISTS (SELECT 1 FROM active_scholarships 
                   WHERE id = @scholarship_id AND is_active = 1)
    BEGIN
        SELECT 'Error' as Result, 'Học bổng không còn hoạt động' as Message;
        RETURN;
    END
    
    DECLARE @new_id UNIQUEIDENTIFIER = NEWID();
    
    INSERT INTO applications (id, user_id, scholarship_id, document_id, cover_letter, additional_notes)
    VALUES (@new_id, @user_id, @scholarship_id, @document_id, @cover_letter, @additional_notes);
    
    SELECT 'Success' as Result, 'Đơn ứng tuyển đã được tạo thành công' as Message, @new_id as ApplicationId;
END;
```

---

## 7. Functions

### 7.1 Utility Functions

```sql
-- Kiểm tra email hợp lệ
CREATE FUNCTION FN_IsValidEmail(@email NVARCHAR(255))
RETURNS BIT
AS
BEGIN
    IF @email LIKE '%@%.%' 
       AND @email NOT LIKE '%@%@%' 
       AND LEN(@email) >= 5
       AND @email NOT LIKE '%..%'
       AND @email NOT LIKE '.%'
       AND @email NOT LIKE '%.'
        RETURN 1;
    
    RETURN 0;
END;

-- Tính tuổi từ ngày sinh
CREATE FUNCTION FN_CalculateAge(@birth_date DATE)
RETURNS INT
AS
BEGIN
    RETURN DATEDIFF(YEAR, @birth_date, GETDATE()) - 
           CASE 
               WHEN MONTH(@birth_date) > MONTH(GETDATE()) OR 
                    (MONTH(@birth_date) = MONTH(GETDATE()) AND DAY(@birth_date) > DAY(GETDATE()))
               THEN 1 
               ELSE 0 
           END;
END;

-- Định dạng kích thước file
CREATE FUNCTION FN_FormatFileSize(@size_bytes INT)
RETURNS NVARCHAR(20)
AS
BEGIN
    DECLARE @result NVARCHAR(20);
    
    IF @size_bytes < 1024
        SET @result = CAST(@size_bytes AS NVARCHAR(10)) + ' B';
    ELSE IF @size_bytes < 1048576
        SET @result = CAST(@size_bytes / 1024 AS NVARCHAR(10)) + ' KB';
    ELSE IF @size_bytes < 1073741824
        SET @result = CAST(@size_bytes / 1048576 AS NVARCHAR(10)) + ' MB';
    ELSE
        SET @result = CAST(@size_bytes / 1073741824 AS NVARCHAR(10)) + ' GB';
    
    RETURN @result;
END;
```

### 7.2 Statistics Functions

```sql
-- Thống kê tổng quan hệ thống
CREATE FUNCTION FN_GetSystemStats()
RETURNS TABLE
AS
RETURN (
    SELECT 
        (SELECT COUNT(*) FROM active_users) as total_users,
        (SELECT COUNT(*) FROM active_users WHERE is_locked = 0) as active_users,
        (SELECT COUNT(*) FROM active_scholarships) as total_scholarships,
        (SELECT COUNT(*) FROM active_scholarships WHERE is_active = 1) as active_scholarships,
        (SELECT COUNT(*) FROM active_applications) as total_applications,
        (SELECT COUNT(*) FROM active_applications WHERE status = 'pending') as pending_applications,
        (SELECT COUNT(*) FROM active_applications WHERE status = 'accepted') as accepted_applications,
        (SELECT COUNT(*) FROM active_documents) as total_documents,
        (SELECT SUM(file_size) FROM active_documents) as total_storage_used
);

-- Thống kê theo user
CREATE FUNCTION FN_GetUserStats(@user_id UNIQUEIDENTIFIER)
RETURNS TABLE
AS
RETURN (
    SELECT 
        u.id,
        u.full_name,
        u.email,
        u.created_at,
        (SELECT COUNT(*) FROM active_applications WHERE user_id = @user_id) as total_applications,
        (SELECT COUNT(*) FROM active_applications WHERE user_id = @user_id AND status = 'pending') as pending_applications,
        (SELECT COUNT(*) FROM active_applications WHERE user_id = @user_id AND status = 'accepted') as accepted_applications,
        (SELECT COUNT(*) FROM active_applications WHERE user_id = @user_id AND status = 'rejected') as rejected_applications,
        (SELECT COUNT(*) FROM favorites WHERE user_id = @user_id) as total_favorites,
        (SELECT COUNT(*) FROM active_documents WHERE user_id = @user_id) as total_documents
    FROM active_users u
    WHERE u.id = @user_id
);

-- Thống kê theo scholarship
CREATE FUNCTION FN_GetScholarshipStats(@scholarship_id UNIQUEIDENTIFIER)
RETURNS TABLE
AS
RETURN (
    SELECT 
        s.id,
        s.title,
        s.country,
        s.degree,
        s.deadline,
        s.created_at,
        (SELECT COUNT(*) FROM active_applications WHERE scholarship_id = @scholarship_id) as total_applications,
        (SELECT COUNT(*) FROM active_applications WHERE scholarship_id = @scholarship_id AND status = 'pending') as pending_applications,
        (SELECT COUNT(*) FROM active_applications WHERE scholarship_id = @scholarship_id AND status = 'accepted') as accepted_applications,
        (SELECT COUNT(*) FROM active_applications WHERE scholarship_id = @scholarship_id AND status = 'rejected') as rejected_applications,
        (SELECT COUNT(*) FROM favorites WHERE scholarship_id = @scholarship_id) as total_favorites
    FROM active_scholarships s
    WHERE s.id = @scholarship_id
);

-- Thống kê theo tháng
CREATE FUNCTION FN_GetMonthlyStats(@year INT, @month INT)
RETURNS TABLE
AS
RETURN (
    SELECT 
        (SELECT COUNT(*) FROM users WHERE YEAR(created_at) = @year AND MONTH(created_at) = @month) as new_users,
        (SELECT COUNT(*) FROM scholarships WHERE YEAR(created_at) = @year AND MONTH(created_at) = @month) as new_scholarships,
        (SELECT COUNT(*) FROM applications WHERE YEAR(submitted_at) = @year AND MONTH(submitted_at) = @month) as new_applications,
        (SELECT COUNT(*) FROM documents WHERE YEAR(uploaded_at) = @year AND MONTH(uploaded_at) = @month) as new_documents
);
```

---

## 8. Triggers

### 8.1 Update Triggers

```sql
-- Trigger cập nhật updated_at cho users
CREATE TRIGGER TR_users_updated_at
ON users
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    
    UPDATE users 
    SET updated_at = GETDATE()
    FROM users u
    INNER JOIN inserted i ON u.id = i.id
    WHERE u.updated_at = i.updated_at; -- Chỉ update nếu updated_at chưa được thay đổi
END;

-- Trigger cập nhật updated_at cho scholarships
CREATE TRIGGER TR_scholarships_updated_at
ON scholarships
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    
    UPDATE scholarships 
    SET updated_at = GETDATE()
    FROM scholarships s
    INNER JOIN inserted i ON s.id = i.id
    WHERE s.updated_at = i.updated_at;
END;

-- Trigger cập nhật updated_at cho applications
CREATE TRIGGER TR_applications_updated_at
ON applications
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    
    UPDATE applications 
    SET updated_at = GETDATE()
    FROM applications a
    INNER JOIN inserted i ON a.id = i.id
    WHERE a.updated_at = i.updated_at;
END;
```

### 8.2 Audit Triggers

```sql
-- Bảng audit log
CREATE TABLE audit_log (
    id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    table_name NVARCHAR(50) NOT NULL,
    record_id UNIQUEIDENTIFIER NOT NULL,
    action NVARCHAR(10) NOT NULL, -- INSERT, UPDATE, DELETE
    old_values NVARCHAR(MAX),
    new_values NVARCHAR(MAX),
    changed_by UNIQUEIDENTIFIER,
    changed_at DATETIME2 DEFAULT GETDATE()
);

-- Trigger audit cho users
CREATE TRIGGER TR_users_audit
ON users
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;
    
    -- INSERT
    IF EXISTS(SELECT * FROM inserted) AND NOT EXISTS(SELECT * FROM deleted)
    BEGIN
        INSERT INTO audit_log (table_name, record_id, action, new_values)
        SELECT 'users', i.id, 'INSERT', 
               CONCAT('email:', i.email, '; full_name:', i.full_name, '; is_locked:', i.is_locked)
        FROM inserted i;
    END
    
    -- UPDATE
    IF EXISTS(SELECT * FROM inserted) AND EXISTS(SELECT * FROM deleted)
    BEGIN
        INSERT INTO audit_log (table_name, record_id, action, old_values, new_values)
        SELECT 'users', i.id, 'UPDATE',
               CONCAT('email:', d.email, '; full_name:', d.full_name, '; is_locked:', d.is_locked),
               CONCAT('email:', i.email, '; full_name:', i.full_name, '; is_locked:', i.is_locked)
        FROM inserted i
        INNER JOIN deleted d ON i.id = d.id;
    END
    
    -- DELETE
    IF EXISTS(SELECT * FROM deleted) AND NOT EXISTS(SELECT * FROM inserted)
    BEGIN
        INSERT INTO audit_log (table_name, record_id, action, old_values)
        SELECT 'users', d.id, 'DELETE',
               CONCAT('email:', d.email, '; full_name:', d.full_name, '; is_locked:', d.is_locked)
        FROM deleted d;
    END
END;
```

---

## 9. Dữ liệu Mặc định

### 9.1 Roles và Permissions

```sql
-- Tạo các vai trò cơ bản
INSERT INTO roles (id, name, description) VALUES 
    ('11111111-1111-1111-1111-111111111111', 'admin', 'Quản trị viên hệ thống'),
    ('22222222-2222-2222-2222-222222222222', 'user', 'Người dùng thông thường'),
    ('33333333-3333-3333-3333-333333333333', 'moderator', 'Người kiểm duyệt nội dung');

-- Tạo admin mặc định
INSERT INTO users (id, email, password, full_name, is_locked) VALUES 
    ('AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA', 'admin@scholarship.com', 
     '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LeUQ.rjuXZXcb2gSi', -- password: admin123
     'System Administrator', 0);

-- Gán role admin
INSERT INTO user_roles (user_id, role_id) VALUES 
    ('AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA', '11111111-1111-1111-1111-111111111111');
```

### 9.2 Sample Data

```sql
-- Dữ liệu mẫu học bổng
INSERT INTO scholarships (id, title, description, country, degree, major, deadline, amount, currency, provider, is_active) VALUES 
    (NEWID(), 'Fulbright Scholarship Program', 'Học bổng toàn phần du học Mỹ', 'USA', 'Master', 'All Majors', '2024-12-31', 50000.00, 'USD', 'Fulbright Commission', 1),
    (NEWID(), 'DAAD Scholarship', 'Học bổng du học Đức', 'Germany', 'PhD', 'Engineering', '2024-11-30', 30000.00, 'EUR', 'DAAD', 1),
    (NEWID(), 'Chevening Scholarship', 'Học bổng du học Anh', 'UK', 'Master', 'Business', '2024-10-15', 40000.00, 'GBP', 'UK Government', 1);

-- Dữ liệu mẫu người dùng
INSERT INTO users (id, email, password, full_name) VALUES 
    (NEWID(), 'student1@example.com', '$2b$12$hashed_password', 'Nguyen Van A'),
    (NEWID(), 'student2@example.com', '$2b$12$hashed_password', 'Tran Thi B');

-- Gán role user cho students
INSERT INTO user_roles (user_id, role_id) 
SELECT u.id, '22222222-2222-2222-2222-222222222222'
FROM users u 
WHERE u.email IN ('student1@example.com', 'student2@example.com');
```

---

## 10. Bảo mật & Quyền truy cập

### 10.1 Database Roles

```sql
-- Tạo database roles
CREATE ROLE db_scholarship_admin;
CREATE ROLE db_scholarship_user;
CREATE ROLE db_scholarship_readonly;

-- Phân quyền cho admin
GRANT SELECT, INSERT, UPDATE, DELETE ON users TO db_scholarship_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON scholarships TO db_scholarship_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON applications TO db_scholarship_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON documents TO db_scholarship_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON favorites TO db_scholarship_admin;
GRANT EXECUTE ON SP_SoftDeleteUserCascade TO db_scholarship_admin;
GRANT EXECUTE ON SP_CleanupOldDeletedRecords TO db_scholarship_admin;

-- Phân quyền cho user
GRANT SELECT ON active_users TO db_scholarship_user;
GRANT SELECT ON active_scholarships TO db_scholarship_user;
GRANT SELECT, INSERT, UPDATE ON applications TO db_scholarship_user;
GRANT SELECT, INSERT, UPDATE ON documents TO db_scholarship_user;
GRANT SELECT, INSERT, DELETE ON favorites TO db_scholarship_user;

-- Phân quyền readonly
GRANT SELECT ON active_users TO db_scholarship_readonly;
GRANT SELECT ON active_scholarships TO db_scholarship_readonly;
GRANT SELECT ON active_applications TO db_scholarship_readonly;
GRANT SELECT ON active_documents TO db_scholarship_readonly;
```

### 10.2 Row Level Security

```sql
-- Bật RLS cho bảng applications
ALTER TABLE applications ENABLE ROW LEVEL SECURITY;

-- Policy: User chỉ có thể xem applications của mình
CREATE SECURITY POLICY policy_applications_user
ON applications
FOR SELECT
TO db_scholarship_user
USING (user_id = CAST(SESSION_CONTEXT(N'user_id') AS UNIQUEIDENTIFIER));

-- Policy: User chỉ có thể cập nhật applications của mình
CREATE SECURITY POLICY policy_applications_user_update
ON applications
FOR UPDATE
TO db_scholarship_user
USING (user_id = CAST(SESSION_CONTEXT(N'user_id') AS UNIQUEIDENTIFIER));

-- Tương tự cho documents
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;

CREATE SECURITY POLICY policy_documents_user
ON documents
FOR ALL
TO db_scholarship_user
USING (user_id = CAST(SESSION_CONTEXT(N'user_id') AS UNIQUEIDENTIFIER));
```

---

## 11. Cron Jobs & Maintenance

### 11.1 Scheduled Tasks

```sql
-- Job dọn dẹp dữ liệu đã xóa (chạy hàng ngày lúc 2:00 AM)
EXEC msdb.dbo.sp_add_job
    @job_name = 'Cleanup Old Deleted Records',
    @enabled = 1;

EXEC msdb.dbo.sp_add_jobstep
    @job_name = 'Cleanup Old Deleted Records',
    @step_name = 'Run Cleanup',
    @command = 'EXEC SP_CleanupOldDeletedRecords @days_threshold = 30';

EXEC msdb.dbo.sp_add_schedule
    @schedule_name = 'Daily Cleanup',
    @freq_type = 4, -- Daily
    @freq_interval = 1,
    @active_start_time = 020000; -- 2:00 AM

EXEC msdb.dbo.sp_attach_schedule
    @job_name = 'Cleanup Old Deleted Records',
    @schedule_name = 'Daily Cleanup';

-- Job cập nhật thống kê (chạy mỗi giờ)
EXEC msdb.dbo.sp_add_job
    @job_name = 'Update Statistics',
    @enabled = 1;

EXEC msdb.dbo.sp_add_jobstep
    @job_name = 'Update Statistics',
    @step_name = 'Update All Stats',
    @command = 'EXEC sp_updatestats';

EXEC msdb.dbo.sp_add_schedule
    @schedule_name = 'Hourly Update',
    @freq_type = 4,
    @freq_interval = 1,
    @freq_subday_type = 8, -- Hours
    @freq_subday_interval = 1;

EXEC msdb.dbo.sp_attach_schedule
    @job_name = 'Update Statistics',
    @schedule_name = 'Hourly Update';
```

### 11.2 Maintenance Scripts

```sql
-- Script backup database
BACKUP DATABASE ScholarshipDB 
TO DISK = 'C:\Backups\ScholarshipDB_' + FORMAT(GETDATE(), 'yyyyMMdd_HHmmss') + '.bak'
WITH COMPRESSION, INIT;

-- Script rebuild indexes
DECLARE @sql NVARCHAR(MAX) = '';
SELECT @sql = @sql + 'ALTER INDEX ALL ON ' + QUOTENAME(SCHEMA_NAME(schema_id)) + '.' + QUOTENAME(name) + ' REBUILD;' + CHAR(13)
FROM sys.tables;
EXEC sp_executesql @sql;

-- Script update statistics
UPDATE STATISTICS users;
UPDATE STATISTICS scholarships;
UPDATE STATISTICS applications;
UPDATE STATISTICS documents;
```

---

## 12. Câu lệnh Sử dụng Mẫu

### 12.1 User Management

```sql
-- Tạo user mới
INSERT INTO users (email, password, full_name) 
VALUES ('newuser@example.com', '$2b$12$hashed_password', 'New User');

-- Tìm user theo email
SELECT * FROM active_users WHERE email = 'user@example.com';

-- Khóa/mở khóa user
UPDATE users SET is_locked = 1 WHERE email = 'user@example.com';
UPDATE users SET is_locked = 0 WHERE email = 'user@example.com';

-- Xóa user và dữ liệu liên quan
EXEC SP_SoftDeleteUserCascade @user_id = 'user-guid';

-- Khôi phục user
EXEC SP_RestoreUser @user_id = 'user-guid';

-- Gán role cho user
INSERT INTO user_roles (user_id, role_id) 
VALUES ('user-guid', 'role-guid');
```

### 12.2 Scholarship Management

```sql
-- Tạo scholarship mới
INSERT INTO scholarships (title, description, country, degree, deadline, amount, currency, provider)
VALUES ('New Scholarship', 'Description here', 'USA', 'Master', '2024-12-31', 50000, 'USD', 'Provider');

-- Tìm kiếm scholarship
EXEC SP_SearchScholarships 
    @search_term = 'engineering',
    @country = 'USA',
    @degree = 'Master',
    @page_number = 1,
    @page_size = 10;

-- Cập nhật scholarship
UPDATE scholarships 
SET title = 'Updated Title', deadline = '2024-12-31' 
WHERE id = 'scholarship-guid';

-- Vô hiệu hóa scholarship
UPDATE scholarships SET is_active = 0 WHERE id = 'scholarship-guid';

-- Xóa scholarship
EXEC SP_SoftDeleteScholarshipCascade @scholarship_id = 'scholarship-guid';
```

### 12.3 Application Management

```sql
-- Tạo application mới
EXEC SP_CreateApplication 
    @user_id = 'user-guid',
    @scholarship_id = 'scholarship-guid',
    @document_id = 'document-guid',
    @cover_letter = 'Cover letter content';

-- Cập nhật trạng thái application
EXEC SP_UpdateApplicationStatus 
    @application_id = 'application-guid',
    @new_status = 'accepted';

-- Lấy applications của user
SELECT * FROM active_applications WHERE user_id = 'user-guid';

-- Lấy applications của scholarship
SELECT * FROM active_applications WHERE scholarship_id = 'scholarship-guid';

-- Xóa application
EXEC SP_SoftDeleteApplication @application_id = 'application-guid';
```

### 12.4 Document Management

```sql
-- Upload document
INSERT INTO documents (user_id, file_url, original_filename, file_size, content_type)
VALUES ('user-guid', '/uploads/cv.pdf', 'cv.pdf', 1024000, 'application/pdf');

-- Lấy documents của user
SELECT * FROM active_documents WHERE user_id = 'user-guid';

-- Xóa document
EXEC SP_SoftDeleteDocument @document_id = 'document-guid';
```

### 12.5 Favorites Management

```sql
-- Thêm vào favorites
INSERT INTO favorites (user_id, scholarship_id) 
VALUES ('user-guid', 'scholarship-guid');

-- Lấy favorites của user
SELECT s.* FROM favorites f
JOIN active_scholarships s ON f.scholarship_id = s.id
WHERE f.user_id = 'user-guid';

-- Xóa khỏi favorites
DELETE FROM favorites 
WHERE user_id = 'user-guid' AND scholarship_id = 'scholarship-guid';
```

### 12.6 Statistics & Reports

```sql
-- Thống kê tổng quan
SELECT * FROM FN_GetSystemStats();

-- Thống kê user
SELECT * FROM FN_GetUserStats('user-guid');

-- Thống kê scholarship
SELECT * FROM FN_GetScholarshipStats('scholarship-guid');

-- Thống kê theo tháng
SELECT * FROM FN_GetMonthlyStats(2024, 10);

-- Báo cáo applications theo trạng thái
SELECT status, COUNT(*) as count
FROM active_applications
GROUP BY status;

-- Báo cáo scholarships theo quốc gia
SELECT country, COUNT(*) as count
FROM active_scholarships
GROUP BY country
ORDER BY count DESC;
```

### 12.7 Maintenance & Cleanup

```sql
-- Dọn dẹp dữ liệu cũ
EXEC SP_CleanupOldDeletedRecords @days_threshold = 30;

-- Cập nhật statistics
UPDATE STATISTICS users;
UPDATE STATISTICS scholarships;
UPDATE STATISTICS applications;

-- Kiểm tra tính toàn vẹn database
DBCC CHECKDB('ScholarshipDB');

-- Xem audit log
SELECT * FROM audit_log 
WHERE changed_at >= DATEADD(DAY, -7, GETDATE())
ORDER BY changed_at DESC;
```

---

## 📋 Tổng kết

Tài liệu này cung cấp một cái nhìn toàn diện về hệ thống database quản lý học bổng, bao gồm:

✅ **Cấu trúc database hoàn chỉnh** với soft delete
✅ **Ràng buộc và validation** đầy đủ
✅ **Stored procedures** cho các thao tác phức tạp
✅ **Functions** hỗ trợ thống kê và utility
✅ **Triggers** tự động cập nhật và audit
✅ **Views** tối ưu truy vấn
✅ **Bảo mật** với row-level security
✅ **Maintenance** và backup procedures
✅ **Dữ liệu mẫu** để test

Hệ thống được thiết kế để đảm bảo tính toàn vẹn dữ liệu, hiệu suất cao, và khả năng mở rộng trong tương lai.