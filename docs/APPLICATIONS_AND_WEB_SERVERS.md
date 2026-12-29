# Applications Basics and Web Servers: reference notes

Reference notes organized around the Applications Basics and Web Server sections of the [KodeKloud DevOps Pre-Requisite Course](https://kodekloud.com/courses/devops-pre-requisite-course/).

## 1. Applications Basics

### An application needs more than source files

Source code is the human-readable instructions written by developers. To run, an application also needs a compatible runtime, its dependencies, and configuration. Running it creates an operating-system process. A web application responds to requests only while an appropriate server process is running.

| Term | Meaning | Examples |
| --- | --- | --- |
| Language | The syntax used to write instructions. | Java, JavaScript, Python |
| Compiler | Translates source code into another representation. | `javac` produces Java bytecode. |
| Runtime | Executes the application. | JVM, Node.js, Python interpreter |
| Framework | Provides reusable application structure and features. | Spring Boot, Express, Flask, Django, Vue |
| Dependency | Another package or library the application needs. | Django itself is a dependency of FRAME's backend. |
| Artifact | A build or packaging output that can be distributed. | JAR, WAR, a frontend `dist/` directory |

Java and JavaScript are different languages. Node.js is a JavaScript runtime, npm manages JavaScript packages and runs project scripts, and Express is a framework used with Node.js.

### Java: compile, package, run

Java commonly follows this path:

```text
Main.java → javac → Main.class containing bytecode → JVM executes it
```

- **JDK — Java Development Kit:** includes development tools such as `javac` and `jar`, along with a runtime.
- **JVM — Java Virtual Machine:** executes Java bytecode on the host platform.
- **JRE — Java Runtime Environment:** the JVM and libraries needed to run Java applications; it is a runtime concept, not necessarily a separate installation you need alongside a JDK.

For an existing simple `Main.java` containing a `Main` class with a main method and no package declaration:

```bash
javac Main.java     # Compile to Main.class
java Main          # Run the compiled class
```

`java Main` names the class, rather than the `Main.class` filename. More complex projects also need the correct classpath or module path so Java can locate application classes and dependencies. See the [javac reference](https://docs.oracle.com/en/java/javase/25/docs/specs/man/javac.html).

**Packaging** arranges the files needed to distribute the application. **Archiving** combines files into one archive; compression reduces their size. A JAR uses ZIP-format archiving and can contain compiled classes, resources, and metadata. A WAR packages a Java web application for a compatible servlet container such as Tomcat.

For that same single-class example:

```bash
jar --create --file app.jar --main-class Main Main.class
java -jar app.jar
```

The entry point allows this JAR to be executed. An ordinary library JAR may have no entry point, and a regular JAR does not automatically bundle all external dependencies. See the [jar reference](https://docs.oracle.com/en/java/javase/25/docs/specs/man/jar.html).

### Build tools automate the lifecycle

Tools such as Maven, Gradle, and Ant automate build tasks. For Maven, `pom.xml` describes the project, its dependencies, and build configuration.

| Maven phase | Meaning |
| --- | --- |
| `clean` | Remove previous build output; this belongs to Maven's separate clean lifecycle. |
| `compile` | Compile application source code. |
| `test` | Run unit tests through the configured test tooling. |
| `package` | Produce the distributable artifact, such as a JAR or WAR. |
| `verify` | Run configured quality checks, including checks on integration-test results. |
| `install` | Copy the artifact into your local Maven repository for use by other local projects. |
| `deploy` | Publish the artifact to a remote artifact repository. |

```bash
mvn clean package
```

This cleans previous output and executes the default lifecycle through packaging, including its earlier phases. A typical project produces its artifact under `target/`. Maven's `deploy` phase publishes artifacts; deploying a running application to a server or Kubernetes is a separate operation. See the [Maven lifecycle guide](https://maven.apache.org/guides/introduction/introduction-to-the-lifecycle.html).

### Node.js and npm

Node.js executes JavaScript outside the browser. For example, `node app.js` starts the code in `app.js`. That code may create an HTTP server, process files, or perform another task; installing Node alone does not start an application.

| File or directory | Purpose |
| --- | --- |
| `package.json` | Declares project metadata, dependencies, and scripts such as `start`, `test`, or `build`. |
| `package-lock.json` | Records the resolved dependency versions and tree used by npm. |
| `node_modules/` | Contains installed dependency packages. |

```bash
npm install        # Resolve/install dependencies; may update the lockfile
npm ci             # Clean install from an existing, matching lockfile
npm start          # Run the project's start script when defined
npm run build      # Run the project's build script when defined
```

A build script is project-specific. A simple Node application may run directly from JavaScript source. Vue applications commonly use a build step to transform source files and bundle browser assets into `dist/`. See the [Node.js introduction](https://nodejs.org/learn/getting-started/introduction-to-nodejs) and [npm package.json reference](https://docs.npmjs.com/cli/v11/configuring-npm/package-json/).

### Python, pip, and virtual environments

Python executes Python applications. pip installs their packages. Using `python -m pip` ties the package operation to the selected Python interpreter.

```bash
python -m pip install -r requirements.txt
python app.py
```

`requirements.txt` lists packages to install. A line such as `some-package==1.2.3` requests that exact package version. Installing into the wrong interpreter or virtual environment can leave the application unable to import a package.

A virtual environment gives a project its own Python package environment. It prevents one project's package versions from interfering with another project's environment. Activation mainly adjusts shell paths; it does not start the application. If all Python commands run inside a container, a host virtual environment is optional. See the [Python environment and package guide](https://docs.python.org/3/tutorial/venv.html).

Python and Node applications usually do not require a separate `javac`-style step before their startup command. Their runtimes can compile code internally, and individual projects may still have build or packaging steps.

## 2. Web Servers

### HTTP connects a client to a running server

A browser or command-line client sends an HTTP request containing a method such as GET, a path, headers, and sometimes a body. A server sends back a status code, headers, and usually response data. HTTPS carries HTTP over TLS encryption.

```text
Browser → server address and port → matching file or application route → response
```

**Static content** is served as stored files: HTML, CSS, browser JavaScript, images, and video files. **Dynamic responses** are produced by application code, for example reading a user's saved films from the database. Browser JavaScript can update a page dynamically even when the JavaScript files themselves are served as static content.

A reverse proxy receives client requests and forwards selected requests to an upstream application server. For example:

```text
Browser → Apache or Nginx → Python application server → application → database
```

### Apache HTTP Server

Apache HTTP Server, often called `httpd`, serves HTTP requests. It can serve static files, route requests to other servers, and provide features through modules.

- **Listen:** the address/port Apache accepts connections on.
- **DocumentRoot:** the filesystem directory used as the website's document root.
- **VirtualHost:** groups configuration for a website, allowing multiple sites on one server.
- **Access log:** records requests and their results.
- **Error log:** records startup problems and request-processing errors.

For example, if the document root is `/var/www/html`, a request for `/about.html` normally maps to `/var/www/html/about.html`, unless other routing or alias rules change that mapping.

On RHEL-style installations:

```text
/etc/httpd/conf/httpd.conf    Main configuration
/etc/httpd/conf.d/*.conf     Additional configuration files
```

The main configuration commonly includes the additional files through `IncludeOptional conf.d/*.conf`. The `.d` name is a convention; an include directive is what loads the files. Ubuntu/Debian packages normally use `/etc/apache2/` and the `apache2` service name instead.

Example checks for a RHEL-style Linux lab:

```bash
sudo apachectl configtest          # Validate configuration syntax
sudo systemctl status httpd        # Inspect service state
sudo journalctl -u httpd -n 50      # Inspect recent service logs
```

After a supported configuration change, validate it before reloading or restarting the service. See [Apache configuration](https://httpd.apache.org/docs/2.4/configuring.html) and the [RHEL configuration layout](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/deploying_web_servers_and_reverse_proxies/setting-apache-http-server_deploying-web-servers-and-reverse-proxies#the-apache-configuration-files_setting-apache-http-server).

### Apache Tomcat

Tomcat is a Java servlet container that also handles HTTP. It runs compatible Java web applications, including applications using Servlets and JSP. Apache HTTP Server and Apache Tomcat are different products.

A common deployment places `shop.war` in Tomcat's configured application directory, often `webapps/`. With the usual deployment settings and a connector on port 8080, its default context path would be `/shop`, giving a URL such as `http://server:8080/shop/`. The port, application directory, and context path are configurable. See the [Tomcat deployment guide](https://tomcat.apache.org/tomcat-10.1-doc/deployer-howto.html).

### Flask and Express

Flask is a Python web framework. Express is a JavaScript web framework used with Node.js. A route connects an HTTP method/path to application code: for example, GET `/health` may return a small JSON health response.

For a Flask example stored in `app.py` with an application named `app`:

```bash
flask --app app run
```

That starts Flask's development server, normally on `127.0.0.1:5000`. An Express application might start with `node app.js`, with its listening port selected by code or configuration; Express does not impose one universal port.

Flask's development server and Django's `runserver` are for development. A production Python deployment uses an appropriate server; for a WSGI application this may be Gunicorn. A Node/Express application can serve HTTP using Node itself. Production deployments also arrange process supervision, configuration, and often a reverse proxy. See [Flask deployment guidance](https://flask.palletsprojects.com/en/stable/deploying/).

### IP addresses, ports, and binding

In `http://192.168.56.10:8080/shop/`, the IP selects the destination network interface, `8080` is the destination port, and `/shop/` is the HTTP path.

| Address or port | Meaning |
| --- | --- |
| `localhost` / `127.0.0.1` | The machine where the client or server is running. Loopback-only listeners accept local connections. |
| `0.0.0.0` as a listening address | Bind to all local IPv4 interfaces; clients normally connect using a real server address. |
| TCP 80 / TCP 443 | Conventional HTTP / HTTPS ports. |
| TCP 8080 | A common configurable application-server port, including in Tomcat examples. |

`localhost` on your laptop refers to your laptop, while `localhost` inside a VM refers to that VM. An application listening only on a VM's loopback address cannot be reached through the VM's network IP. Remote reachability also depends on routing, firewall rules, and any VM port forwarding.

Installing server software does not necessarily start it. A foreground server stops when its process ends. Service managers such as systemd, when configured, can start applications at boot and restart failed processes.

### Common failures and useful checks

| Symptom | Meaning or likely area to investigate |
| --- | --- |
| Connection refused | No listener at that address/port, or the connection was actively rejected. |
| Connection times out | The destination may be unreachable or traffic may be dropped by network/firewall rules. |
| HTTP 403 | The server understood the request but refuses access. |
| HTTP 404 | The responding server could not find the requested resource or route. |
| HTTP 500 | A server-side failure occurred; inspect application/server logs. |
| HTTP 502 | A gateway/proxy received an invalid response from an upstream server. |
| Address already in use | Another socket conflicts with the address/port the application is trying to bind. |
| Missing module/package | A dependency is absent, or the application is using a different runtime environment than expected. |

An HTTP error means an HTTP server responded; a connection failure happens before an HTTP response is received. See the [HTTP status reference](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status).

```bash
curl -v http://127.0.0.1:8080/     # Inspect connection details and HTTP response
ss -lntp                          # List listening TCP sockets and available process details
ps aux                            # List running processes
```

## 3. How this connects to FRAME

In the local preview, Node.js runs Vite, which serves the Vue frontend on port 5174. The browser executes the frontend JavaScript. Requests to `/api/...` go through Vite's proxy to Django on port 8001. Django executes Python and accesses its configured database. The intended full stack uses PostgreSQL; the quick local preview uses SQLite.

```text
Browser → Vite :5174 → frontend files
Browser → Vite :5174 /api/... → Django :8001 → database
```

The recent outage occurred because the local server processes had stopped. The source files and saved data were still present, but there were no listeners to serve the pages. Starting the processes restored access.

For the same application, building prepares the deployable output, deployment places/configures it in its target environment, and running starts the process that actually handles work.
