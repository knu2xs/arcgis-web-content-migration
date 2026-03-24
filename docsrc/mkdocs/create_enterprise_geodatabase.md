## 0) What you’re building (high-level)

You’re doing this in two phases:

1.  **SQL Server setup (SSMS):** Create the database, create instance-level logins, map them to database users, ensure each has a matching **schema**, and grant the minimal database permissions needed.
2.  **ArcGIS Pro enablement:** Connect as **SDE**, then **Enable Enterprise Geodatabase** using the ArcGIS Server **keycodes** authorization file.

## 1) Prerequisites / inputs to have ready

*   **SQL Server instance** reachable from where you’ll run ArcGIS Pro (or at least from an admin workstation).
*   **SSMS access** with rights to create databases and manage logins/users on that instance (e.g., an admin/SA-equivalent account).
*   Credentials you intend to use for:
    *   **Geodatabase administrator**: `sde` (recommended to keep the username as `sde`).
    *   **Data owner**: can be a different name (whatever the client wants), but it must own its schema and will be used to load/own datasets.
*   Access to the **ArcGIS Server machine** (or at minimum its license files) to retrieve the **keycodes** file used as the authorization input.

## 2) SQL Server (SSMS): Create the new database

### 2.1 Create the database

1.  In SSMS, expand your SQL Server instance.
2.  Right-click **Databases** → **New Database…**
3.  Name it (e.g., `NorthSlope`).
4.  Accept defaults unless you have a specific performance/storage reason to change them (Richard emphasized that most users don’t need filegroup/autogrowth tuning for typical cases).

✅ Outcome: A new, empty database exists (no geodatabase objects yet).

## 3) SQL Server (SSMS): Create instance-level logins (critical settings)

Richard called out a key gotcha: **password expiration / forced change causes downstream issues**, so ensure those are disabled.

### 3.1 Create the `sde` login

1.  Go to **Security** → **Logins** → right-click **New Login…**
2.  Create a SQL login named: `sde` (recommended).
3.  Set a password and ensure:
    *   **Enforce password policy**: Richard demonstrated turning this off in his flow (at minimum, ensure the next two are off).
    *   **Enforce password expiration**: **OFF**
    *   **User must change password at next login**: **OFF**

### 3.2 Create the “data owner” login

Repeat the same process for the data owner login (name can vary; in the demo it was essentially “data”).

*   Apply the same password-expiration/forced-change guidance.

✅ Outcome: You now have two **instance-level logins** created.

## 4) SQL Server (SSMS): Map logins to database users + create matching schemas

Richard’s pattern:

*   Logins exist at the **instance** level.
*   You must map each login into the **new database** as a **database user**.
*   Each database user must **own a schema with the same name**, because ArcGIS workflows expect that alignment.

### 4.1 Map `sde` login into the new database (and create schema)

1.  In **Security → Logins**, right-click the `sde` login → **Properties**.
2.  Go to **User Mapping** (or the equivalent tab used in the walkthrough).
3.  Check your new database (e.g., `NorthSlope`) to create a database user for `sde`.
4.  Ensure a schema named `sde` exists and is associated as the default/owned schema (the “dialog way” auto-creates it when you provide the schema name).

### 4.2 Temporarily grant `sde` elevated rights (DB owner) to enable the geodatabase

Richard’s approach (for the enable step): make `sde` **db\_owner** so it can set required database-level properties during enablement.

*   In the same mapping area, add `sde` to **db\_owner** for the new database.

> He noted you *can* make `sde` sysadmin, but he prefers not to—he keeps the scope at the database where possible.

### 4.3 Map the data owner login into the database + create its schema

You can do this via mapping dialog or manually. Richard showed both:

**Option A (dialog does it for you):**

1.  Login properties → **User Mapping** → check the database.
2.  Provide schema name matching the user; the dialog creates/assigns it.

**Option B (manual schema creation):**

1.  In the database, create a **New Schema…**
2.  Name the schema the same as the data owner (e.g., `data`)
3.  Set **Owner** to that user/login.

## 5) SQL Server (SSMS): Grant the data owner the *specific* database permissions it needs

Richard’s minimum set for the data owner at the **database** level:

*   **CREATE TABLE**
*   **CREATE VIEW**
*   **CREATE PROCEDURE**

This supports the data owner creating/owning datasets (since it owns the schema, it owns the objects it creates).

✅ Outcome:

*   `sde` can perform geodatabase enablement actions (temporarily via db\_owner).
*   Data owner can create/own tables and views in its schema.

## 6) Clarifying what “schema” means (as explained in the discussion)

You called out schema confusion, and Richard clarified:

*   In this context, a database **schema** is a **container/namespace** inside the database that owns objects like tables, views, stored procedures, etc.
*   ArcGIS workflows are narrower and expect the pattern:
    *   login/user exists
    *   database user exists
    *   **schema exists with the same name**
    *   that user owns the schema

## 7) ArcGIS Pro: Create the database connection as `sde`

1.  In ArcGIS Pro, add a **Database Connection**.
2.  Point it at the SQL Server instance + the new database.
3.  Authenticate as `sde`.
4.  Once connected, Pro will indicate it’s **not yet a geodatabase** and you need to enable it.

## 8) ArcGIS Pro: Enable Enterprise Geodatabase (authorization file)

Richard’s key points:

*   You enable from Pro **using the `sde` connection**.
*   You must supply an **authorization file**—he used the ArcGIS Server licensing keycodes file for this.

### 8.1 Locate the keycodes authorization file on the ArcGIS Server machine

He stated the file lives under **Program Files** on the **C:** drive, regardless of where ArcGIS is installed, and specifically navigated to the **sysgen keycodes** area.

*   The file is a **text keycodes file** created during ArcGIS Server licensing, and it contains an entry for “SDE/geodatabase”.

### 8.2 Run Enable in ArcGIS Pro

1.  Right-click the `sde` connection in Pro.
2.  Choose **Enable Enterprise Geodatabase**.
3.  Provide the **keycodes** authorization file.
4.  Run the tool.

✅ Outcome: The SDE system tables, views, and stored procedures are created (the “geodatabase metadata tables” Richard referenced).

## 9) After enablement: what to do about `sde` permissions

Richard noted:

*   After enabling, it’s **possible** to reduce `sde` from db\_owner to a narrower set of rights, but:
    *   It becomes more complex to manage.
    *   Upgrades often require elevated permissions again.
    *   His practical approach is: **use a strong `sde` password and limit who knows it**, and it’s often acceptable to leave db\_owner in place.

## 10) Quick validation checklist (post-setup)

Use this to confirm you’re “done” with the new Enterprise GDB setup:

*   [ ] Database exists in SQL Server.
*   [ ] Instance-level logins exist: `sde` and data owner.
*   [ ] Logins mapped to the database as users.
*   [ ] Each user owns a schema with the same name (`sde` schema, data owner schema).
*   [ ] Data owner has DB permissions: create table/view/procedure.
*   [ ] ArcGIS Pro connects as `sde`.
*   [ ] Enable Enterprise Geodatabase succeeds using the ArcGIS Server keycodes authorization file.
*   [ ] You can see new geodatabase system objects created after enablement.
