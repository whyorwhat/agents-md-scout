# Labeled graph communities

Complete inventory: 50 communities.

## Community 0: Gin Context API and Core Package

Combines Gin context behavior tests—covering request binding, parameters, handler and state management, aborts, content negotiation, and response rendering—with a broad central package community whose specific domain responsibilities are not evident in the supplied graph.

Evidence: [{"node_id":"context_test_testcontextautobindjson","source_file":"context_test.go","source_location":"L1376"},{"node_id":"context_test_testcontextgetint","source_file":"context_test.go","source_location":"L250"},{"node_id":"context_test_testcontexthandlers","source_file":"context_test.go","source_location":"L180"},{"node_id":"context_test_testcontextnegotiationwithjson","source_file":"context_test.go","source_location":"L1100"},{"node_id":"context_test_testcontextrenderjson","source_file":"context_test.go","source_location":"L657"}]

## Community 1: Gin Engine Routing and Request Runtime

Combines the Engine's route registration and listing, HTTP request handling and serving, listener startup, fallback handlers, middleware, template configuration, and runtime diagnostics with its central routing and request-handling role.

Evidence: [{"node_id":"gin_go_gin_engine","source_file":"gin.go","source_location":"L54"},{"node_id":"gin_engine_handlehttprequest","source_file":"gin.go","source_location":"L367"},{"node_id":"gin_engine_addroute","source_file":"gin.go","source_location":"L246"},{"node_id":"gin_test_testnoroutewithglobalhandlers","source_file":"gin_test.go","source_location":"L343"},{"node_id":"mode_setmode","source_file":"mode.go","source_location":"L52"}]

## Community 10: HTTP Response Writer and Tests

Implements Gin's responseWriter wrapper and base status, size, write, flush, hijack, and reset behavior, with version-specific HTTP interface support. Includes tests covering response writer operations and interactions with net/http interfaces.

Evidence: [{"node_id":"gin_responsewriter","source_file":"response_writer.go","source_location":"L42"},{"node_id":"gin_responsewriterbase","source_file":"response_writer.go","source_location":"L19"},{"node_id":"gin_responsewriter_writeheadernow","source_file":"response_writer.go","source_location":"L65"},{"node_id":"response_writer_test_testresponsewriterhijack","source_file":"response_writer_test.go","source_location":"L99"}]

## Community 11: Logger Middleware and Formatting

Provides configurable Gin logging middleware, formatter and color helpers, error logging, and writer-based configuration. Its tests exercise formatter output, colors, configuration, skipped paths, and logger behavior; the graph also includes the HandlerFunc type and Context.Stream method.

Evidence: [{"node_id":"logger_loggerwithconfig","source_file":"logger.go","source_location":"L187"},{"node_id":"gin_logformatter","source_file":"logger.go","source_location":"L45"},{"node_id":"logger_test_testdefaultlogformatter","source_file":"logger_test.go","source_location":"L232"},{"node_id":"gin_context_stream","source_file":"context.go","source_location":"L901"}]

## Community 12: HTTP Response Renderers

Implements response rendering for JSON variants, MessagePack, and strings, including content-type writing and response-writer output. Also includes a panic-render test.

Evidence: [{"node_id":"render_json","source_file":"render/json.go","source_location":"L17"},{"node_id":"render_msgpack","source_file":"render/msgpack.go","source_location":"L14"},{"node_id":"render_string","source_file":"render/text.go","source_location":"L14"},{"node_id":"render_json_render","source_file":"render/json.go","source_location":"L51"},{"node_id":"gin_testpanicrender","source_file":"context_test.go","source_location":"L632"}]

## Community 13: Context Binding, Request Headers, and Utility Helpers

Covers context binding and request metadata helpers (headers, content type, client IP, WebSocket checks, and format negotiation), default binding selection, and general utilities such as path, flag, and Accept parsing. Includes tests for these utilities and binding behavior.

Evidence: [{"node_id":"gin_context_bind","source_file":"context.go","source_location":"L532"},{"node_id":"gin_context_shouldbind","source_file":"context.go","source_location":"L586"},{"node_id":"gin_context_clientip","source_file":"context.go","source_location":"L651"},{"node_id":"utils_joinpaths","source_file":"utils.go","source_location":"L124"},{"node_id":"utils_test_testfilterflags","source_file":"utils_test.go","source_location":"L74"}]

## Community 14: Renderer Tests and HTML Debug Rendering

Primarily tests renderers across JSON, MessagePack, protobuf, XML, YAML, strings, data, and HTML debug templates, including failure and panic cases. Also contains the HTML debug renderer's Instance method.

Evidence: [{"node_id":"render_htmldebug_instance","source_file":"render/html.go","source_location":"L59"},{"node_id":"render_render_test_testrenderjson","source_file":"render/render_test.go","source_location":"L52"},{"node_id":"render_render_test_testrendermsgpack","source_file":"render/render_test.go","source_location":"L28"},{"node_id":"render_render_test_testrenderxml","source_file":"render/render_test.go","source_location":"L301"},{"node_id":"render_render_test_testrenderhtmldebugfiles","source_file":"render/render_test.go","source_location":"L422"}]

## Community 15: HTTP Basic Authentication

Implements Basic Auth account handling, authorization-header parsing, credential lookup, and secure credential comparison. Includes tests for success, failure, custom realms, and authorization headers.

Evidence: [{"node_id":"auth_basicauth","source_file":"auth.go","source_location":"L67"},{"node_id":"auth_basicauthforrealm","source_file":"auth.go","source_location":"L43"},{"node_id":"auth_processaccounts","source_file":"auth.go","source_location":"L71"},{"node_id":"auth_securecompare","source_file":"auth.go","source_location":"L90"},{"node_id":"auth_test_testbasicauth","source_file":"auth_test.go","source_location":"L16"}]

## Community 16: Request Binding and Form Mapping

Provides request binding across form, multipart, form-post, query, JSON, MsgPack, XML, and YAML formats. Shared dispatch routes Bind calls to format-specific binders; form mapping and YAML decoding are also covered by supporting tests and benchmarks.

Evidence: [{"node_id":"binding_binding_bind","source_file":"binding/binding.go","source_location":"L29"},{"node_id":"binding_form_mapping_mapform","source_file":"binding/form_mapping.go","source_location":"L23"},{"node_id":"binding_formbinding_bind","source_file":"binding/form.go","source_location":"L19"},{"node_id":"binding_jsonbinding_bind","source_file":"binding/json.go","source_location":"L27"},{"node_id":"binding_yamlbinding_bind","source_file":"binding/yaml.go","source_location":"L21"}]

## Community 17: Request Binding Tests

Tests request binding behavior, especially form and query inputs: time and type conversion, invalid names, ignored fields, existence checks, validation, and boolean parsing. Also includes a protobuf body-binding test and a request-with-body helper.

Evidence: [{"node_id":"binding_binding_body_test_testbindingbodyproto","source_file":"binding/binding_body_test.go","source_location":"L62"},{"node_id":"binding_binding_test_requestwithbody","source_file":"binding/binding_test.go","source_location":"L1363"},{"node_id":"binding_binding_test_testbindingformfortime","source_file":"binding/binding_test.go","source_location":"L255"},{"node_id":"binding_binding_test_testbindingqueryboolfail","source_file":"binding/binding_test.go","source_location":"L477"},{"node_id":"binding_binding_test_testvalidationfails","source_file":"binding/binding_test.go","source_location":"L687"}]

## Community 18: HTTP response rendering and content negotiation

Context response helpers render HTML, JSON variants, XML, YAML, Protocol Buffers, SSE, redirects, and reader-backed data through a shared Render path. Negotiation selects response formats, with a status check for whether a body is allowed.

Evidence: [{"node_id":"gin_context_render","source_file":"context.go","source_location":"L770"},{"node_id":"gin_context_negotiate","source_file":"context.go","source_location":"L933"},{"node_id":"gin_context_json","source_file":"context.go","source_location":"L821"},{"node_id":"gin_context_datafromreader","source_file":"context.go","source_location":"L870"},{"node_id":"context_bodyallowedforstatus","source_file":"context.go","source_location":"L700"}]

## Community 19: Travis CI build and notification configuration

The Travis configuration defines Go build settings, a job matrix, setup and install stages, scripts, and after-success behavior, along with webhook notifications for build outcomes.

Evidence: [{"node_id":"travis","source_file":".travis.yml","source_location":"L1"},{"node_id":"travis_matrix","source_file":".travis.yml","source_location":"L4"},{"node_id":"travis_script","source_file":".travis.yml","source_location":"L32"},{"node_id":"travis_notifications_webhooks","source_file":".travis.yml","source_location":"L42"},{"node_id":"travis_after_success","source_file":".travis.yml","source_location":"L38"}]

## Community 2: Router groups, HTTP routes, and static file serving

Defines the IRouter/IRoutes interfaces and RouterGroup for grouping routes, registering HTTP methods, middleware, and static handlers. The ginS wrapper exposes engine setup, route registration, templates, and server run methods. Also includes path cleaning helpers and their tests, plus filesystem wrappers used for static serving.

Evidence: [{"node_id":"gin_irouter","source_file":"routergroup.go","source_location":"L15"},{"node_id":"routergroup_go_gin_iroutes","source_file":"routergroup.go","source_location":"L21"},{"node_id":"routergroup_go_gin_routergroup","source_file":"routergroup.go","source_location":"L41"},{"node_id":"gin_routergroup_static","source_file":"routergroup.go","source_location":"L166"},{"node_id":"gins_gins_engine","source_file":"ginS/gins.go","source_location":"L18"}]

## Community 20: JSON, MsgPack, Protobuf, and XML body bindings

Implements request-body binding for JSON, MsgPack, Protobuf, and XML formats. BindingBody exposes BindBody, while ShouldBindBodyWith and format-specific decoders connect these implementations to body binding.

Evidence: [{"node_id":"binding_binding_go_binding_bindingbody","source_file":"binding/binding.go","source_location":"L34"},{"node_id":"binding_jsonbinding","source_file":"binding/json.go","source_location":"L21"},{"node_id":"binding_msgpackbinding","source_file":"binding/msgpack.go","source_location":"L15"},{"node_id":"binding_protobufbinding","source_file":"binding/protobuf.go","source_location":"L14"},{"node_id":"binding_xmlbinding","source_file":"binding/xml.go","source_location":"L14"}]

## Community 21: Form and query bindings with binding tests

Contains form, multipart-form, POST-form, and query binding types, their names, and binding tests. Tests cover JSON number handling and MsgPack and Protobuf bindings, including failure cases.

Evidence: [{"node_id":"binding_formbinding","source_file":"binding/form.go","source_location":"L11"},{"node_id":"binding_formmultipartbinding","source_file":"binding/form.go","source_location":"L13"},{"node_id":"binding_formpostbinding","source_file":"binding/form.go","source_location":"L12"},{"node_id":"binding_querybinding","source_file":"binding/query.go","source_location":"L9"},{"node_id":"binding_binding_test_testbindingmsgpack","source_file":"binding/binding_test.go","source_location":"L667"}]

## Community 22: Data, Protobuf, and redirect rendering

Implements Data and Protobuf renderers and redirect rendering, each with Render and WriteContentType methods. The community also includes render tests and related Gin and context files.

Evidence: [{"node_id":"render_data","source_file":"render/data.go","source_location":"L10"},{"node_id":"render_protobuf","source_file":"render/protobuf.go","source_location":"L14"},{"node_id":"render_redirect","source_file":"render/redirect.go","source_location":"L13"},{"node_id":"render_render_17_test_testrenderpurejson","source_file":"render/render_17_test.go","source_location":"L16"},{"node_id":"render_render_test_testrenderredirect","source_file":"render/render_test.go","source_location":"L317"}]

## Community 23: Router and middleware performance benchmarks

Benchmark suite measuring request handling across route counts, parameter counts, response formats, and recovery/logger middleware. Shared request-running and mock-writer helpers support the benchmarks; the community also contains the Recovery middleware function.

Evidence: [{"node_id":"benchmarks_test_benchmark404","source_file":"benchmarks_test.go","source_location":"L102"},{"node_id":"benchmarks_test_benchmarkloggermiddleware","source_file":"benchmarks_test.go","source_location":"L27"},{"node_id":"benchmarks_test_benchmarkoneroute","source_file":"benchmarks_test.go","source_location":"L14"},{"node_id":"benchmarks_test_runrequest","source_file":"benchmarks_test.go","source_location":"L148"},{"node_id":"recovery_recovery","source_file":"recovery.go","source_location":"L30"}]

## Community 24: Context control-flow and middleware tests

Tests exercise middleware chains, abort and failure behavior, route/method fallback, response writes, and related logger and recovery error cases. The community also includes Context methods for advancing the chain, aborting with status or error, and reading status.

Evidence: [{"node_id":"gin_context_abortwitherror","source_file":"context.go","source_location":"L161"},{"node_id":"gin_context_next","source_file":"context.go","source_location":"L121"},{"node_id":"middleware_test_testmiddlewareabort","source_file":"middleware_test.go","source_location":"L155"},{"node_id":"middleware_test_testmiddlewarefailhandlerschain","source_file":"middleware_test.go","source_location":"L205"},{"node_id":"middleware_test_testmiddlewarenoroute","source_file":"middleware_test.go","source_location":"L45"}]

## Community 25: Server and listener integration tests

Integration tests cover server startup and requests, including ports, TLS, Unix sockets, file descriptors, empty configuration, parameter limits, and concurrent context handling. Shared request helpers support these cases.

Evidence: [{"node_id":"gin_integration_test_testbadfiledescriptor","source_file":"gin_integration_test.go","source_location":"L168"},{"node_id":"gin_integration_test_testconcurrenthandlecontext","source_file":"gin_integration_test.go","source_location":"L183"},{"node_id":"gin_integration_test_testrequest","source_file":"gin_integration_test.go","source_location":"L23"},{"node_id":"gin_integration_test_testruntls","source_file":"gin_integration_test.go","source_location":"L56"},{"node_id":"gin_integration_test_testunixsocket","source_file":"gin_integration_test.go","source_location":"L108"}]

## Community 26: HTML template rendering backends

Provides HTML rendering and shared Render abstractions, including debug and production template modes, template loading, delimiter configuration, instance creation, and content-type writing. Includes tests for rendering templates and empty template names.

Evidence: [{"node_id":"render_html","source_file":"render/html.go","source_location":"L41"},{"node_id":"render_html_go_render_htmlrender","source_file":"render/html.go","source_location":"L21"},{"node_id":"render_htmldebug","source_file":"render/html.go","source_location":"L33"},{"node_id":"render_htmlproduction","source_file":"render/html.go","source_location":"L27"},{"node_id":"render_render_go_render_render","source_file":"render/render.go","source_location":"L10"}]

## Community 27: URI Binding Tests and API Benchmarks

Tests URI binding and error handling through BindUri and ShouldBindUri, alongside GitHub API router tests and sequential/parallel benchmarks. The community also includes the URI-binding context methods exercised by those tests.

Evidence: [{"node_id":"githubapi_test_testbinduri","source_file":"githubapi_test.go","source_location":"L310"},{"node_id":"githubapi_test_testbindurierror","source_file":"githubapi_test.go","source_location":"L332"},{"node_id":"githubapi_test_testgithubapi","source_file":"githubapi_test.go","source_location":"L385"},{"node_id":"githubapi_test_benchmarkgithub","source_file":"githubapi_test.go","source_location":"L438"},{"node_id":"gin_context_binduri","source_file":"context.go","source_location":"L559"}]

## Community 28: Time and Duration Context Accessors and Test Types

Groups context accessors for deadlines, times, and durations with time-related test structs and formatting helpers. The records connect these elements to Go time.Time and time.Duration types; LogFormatterParams is also present in the community.

Evidence: [{"node_id":"gin_context_deadline","source_file":"context.go","source_location":"L995"},{"node_id":"gin_context_getduration","source_file":"context.go","source_location":"L269"},{"node_id":"gin_context_gettime","source_file":"context.go","source_location":"L261"},{"node_id":"binding_foobarstructfortimetype","source_file":"binding/binding_test.go","source_location":"L43"},{"node_id":"gin_logformatterparams","source_file":"logger.go","source_location":"L48"}]

## Community 29: Panic Recovery Middleware and Tests

Implements recovery middleware with writer-aware recovery, stack/source helpers, and time formatting. Tests cover handler panics, abort behavior, and source reporting.

Evidence: [{"node_id":"recovery_recoverywithwriter","source_file":"recovery.go","source_location":"L35"},{"node_id":"recovery_stack","source_file":"recovery.go","source_location":"L81"},{"node_id":"recovery_source","source_file":"recovery.go","source_location":"L108"},{"node_id":"recovery_test_testpanicinhandler","source_file":"recovery_test.go","source_location":"L22"},{"node_id":"recovery_test_testpanicwithabort","source_file":"recovery_test.go","source_location":"L50"}]

## Community 3: Form, query, and URI binding tests

A binding test suite with representative structs for primitive, pointer, map, slice, and nested values. Tests exercise form and multipart posts, defaults, query and URI binding, plus failures and nil JSON bodies; helper functions construct request bodies.

Evidence: [{"node_id":"binding_binding_test","source_file":"binding/binding_test.go","source_location":"L1"},{"node_id":"binding_binding_test_testbindingform","source_file":"binding/binding_test.go","source_location":"L231"},{"node_id":"binding_binding_test_testbindingformmultipart","source_file":"binding/binding_test.go","source_location":"L616"},{"node_id":"binding_binding_test_testbindingquery","source_file":"binding/binding_test.go","source_location":"L453"},{"node_id":"binding_binding_test_testuribinding","source_file":"binding/binding_test.go","source_location":"L727"}]

## Community 30: JSON rendering and error support

Contains PureJSON rendering methods and internal JSON implementation files, including JSON iterator integration. Also includes errors-related source and test files, with a test for error behavior.

Evidence: [{"node_id":"render_purejson","source_file":"render/json_17.go","source_location":"L16"},{"node_id":"render_purejson_render","source_file":"render/json_17.go","source_location":"L21"},{"node_id":"internal_json_json","source_file":"internal/json/json.go","source_location":"L1"},{"node_id":"internal_json_jsoniter","source_file":"internal/json/jsoniter.go","source_location":"L1"},{"node_id":"errors","source_file":"errors.go","source_location":"L1"}]

## Community 31: Context streaming and response recorder tests

Tests context reset and streaming behavior, including a client-gone case. The test response recorder embeds the standard HTTP test recorder and supplies close-client and close-notify methods.

Evidence: [{"node_id":"gin_testresponserecorder","source_file":"context_test.go","source_location":"L1747"},{"node_id":"context_test_createtestresponserecorder","source_file":"context_test.go","source_location":"L1760"},{"node_id":"context_test_testcontextstream","source_file":"context_test.go","source_location":"L1767"},{"node_id":"context_test_testcontextstreamwithclientgone","source_file":"context_test.go","source_location":"L1786"},{"node_id":"gin_testresponserecorder_closeclient","source_file":"context_test.go","source_location":"L1756"}]

## Community 32: XML marshaling for H and render test map

Provides XML marshaling methods for the H map type and a render-test XML map, using XML encoder and start-element types. A utility test exercises marshaling H.

Evidence: [{"node_id":"gin_h","source_file":"utils.go","source_location":"L53"},{"node_id":"gin_h_marshalxml","source_file":"utils.go","source_location":"L56"},{"node_id":"render_xmlmap","source_file":"render/render_test.go","source_location":"L218"},{"node_id":"render_xmlmap_marshalxml","source_file":"render/render_test.go","source_location":"L221"},{"node_id":"utils_test_testmarshalxmlforh","source_file":"utils_test.go","source_location":"L130"}]

## Community 33: Codecov coverage notification configuration

A Codecov YAML configuration organized around coverage notifications, with a Gitter notification target and associated default URL setting.

Evidence: [{"node_id":"codecov","source_file":"codecov.yml","source_location":"L1"},{"node_id":"codecov_coverage","source_file":"codecov.yml","source_location":"L1"},{"node_id":"codecov_coverage_notify","source_file":"codecov.yml","source_location":"L2"},{"node_id":"codecov_notify_gitter","source_file":"codecov.yml","source_location":"L3"},{"node_id":"codecov_default_url","source_file":"codecov.yml","source_location":"L5"}]

## Community 34: Query parameter accessors and JSONP response

Context methods for reading query parameters as strings, arrays, or values with defaults, plus JSONP output. Accessor variants delegate to the shared query-reading methods.

Evidence: [{"node_id":"gin_context_defaultquery","source_file":"context.go","source_location":"L342"},{"node_id":"gin_context_getquery","source_file":"context.go","source_location":"L357"},{"node_id":"gin_context_getqueryarray","source_file":"context.go","source_location":"L373"},{"node_id":"gin_context_jsonp","source_file":"context.go","source_location":"L810"},{"node_id":"gin_context_query","source_file":"context.go","source_location":"L330"}]

## Community 35: Handler chain inspection and naming

Context accessors expose the current handler and handler names; helper logic derives function names and the handler chain's last entry. Includes a function-name test.

Evidence: [{"node_id":"gin_context_handler","source_file":"context.go","source_location":"L110"},{"node_id":"gin_context_handlername","source_file":"context.go","source_location":"L95"},{"node_id":"gin_context_handlernames","source_file":"context.go","source_location":"L101"},{"node_id":"gin_handlerschain_last","source_file":"gin.go","source_location":"L34"},{"node_id":"utils_nameoffunction","source_file":"utils.go","source_location":"L120"}]

## Community 36: Benchmark mock HTTP response writer

A benchmark test double implementing HTTP response-writer methods for headers, status, byte writes, and string writes.

Evidence: [{"node_id":"gin_mockwriter","source_file":"benchmarks_test.go","source_location":"L124"},{"node_id":"gin_mockwriter_header","source_file":"benchmarks_test.go","source_location":"L134"},{"node_id":"gin_mockwriter_write","source_file":"benchmarks_test.go","source_location":"L138"},{"node_id":"gin_mockwriter_writeheader","source_file":"benchmarks_test.go","source_location":"L146"},{"node_id":"gin_mockwriter_writestring","source_file":"benchmarks_test.go","source_location":"L142"}]

## Community 37: Binding tests for forms and struct fields

Tests exercise binding of form-post requests, slice defaults, struct fields, time durations, and handling of an unknown channel type.

Evidence: [{"node_id":"binding_binding_test_formpostrequest","source_file":"binding/binding_test.go","source_location":"L1377"},{"node_id":"binding_binding_test_testbindingslicedefault","source_file":"binding/binding_test.go","source_location":"L1383"},{"node_id":"binding_binding_test_testbindingstructfield","source_file":"binding/binding_test.go","source_location":"L1395"},{"node_id":"binding_binding_test_testbindingtimeduration","source_file":"binding/binding_test.go","source_location":"L1417"},{"node_id":"binding_binding_test_testbindingunknowntypechan","source_file":"binding/binding_test.go","source_location":"L1407"}]

## Community 38: POST form parameter accessors

Context methods retrieve POST form values and arrays, including defaulted and checked accessors. Array retrieval is used by the related accessor methods.

Evidence: [{"node_id":"gin_context_defaultpostform","source_file":"context.go","source_location":"L402"},{"node_id":"gin_context_getpostform","source_file":"context.go","source_location":"L416"},{"node_id":"gin_context_getpostformarray","source_file":"context.go","source_location":"L432"},{"node_id":"gin_context_postform","source_file":"context.go","source_location":"L394"},{"node_id":"gin_context_postformarray","source_file":"context.go","source_location":"L425"}]

## Community 39: Query and POST form map accessors

Context methods retrieve query-parameter and POST-form maps, with a shared helper for map extraction and corresponding convenience accessors.

Evidence: [{"node_id":"gin_context_get_783923","source_file":"context.go","source_location":"L475"},{"node_id":"gin_context_getpostformmap","source_file":"context.go","source_location":"L458"},{"node_id":"gin_context_getquerymap","source_file":"context.go","source_location":"L388"},{"node_id":"gin_context_postformmap","source_file":"context.go","source_location":"L451"},{"node_id":"gin_context_querymap","source_file":"context.go","source_location":"L381"}]

## Community 4: Route tree matching, parameters, and tests

Implements the HTTP method route trees and their nodes, route insertion and lookup, wildcard and parameter handling, case-insensitive path recovery, and fixed-path redirects. Includes parameter helpers and extensive tests for conflicts, wildcards, path matching, and trailing-slash redirects; also contains handler-chain and parameter data structures.

Evidence: [{"node_id":"gin_methodtree","source_file":"tree.go","source_location":"L42"},{"node_id":"gin_node","source_file":"tree.go","source_location":"L88"},{"node_id":"gin_node_addroute","source_file":"tree.go","source_location":"L125"},{"node_id":"gin_node_getvalue","source_file":"tree.go","source_location":"L372"},{"node_id":"gin_redirectfixedpath","source_file":"gin.go","source_location":"L460"}]

## Community 40: Adapters between net/http handlers and Gin handlers

Provides WrapF and WrapH helpers for wrapping standard net/http handler functions and handlers. Tests exercise both wrappers.

Evidence: [{"node_id":"utils_test_testwrap","source_file":"utils_test.go","source_location":"L32"},{"node_id":"utils_wrapf","source_file":"utils.go","source_location":"L39"},{"node_id":"utils_wraph","source_file":"utils.go","source_location":"L46"},{"node_id":"go_type_net_http_handler","source_file":"","source_location":""},{"node_id":"go_type_net_http_handlerfunc","source_file":"","source_location":""}]

## Community 41: Successful JSON, XML, and YAML binding tests

Tests successful request-body binding for JSON, XML, and YAML, using a shared body-binding test helper.

Evidence: [{"node_id":"binding_binding_test_testbindingjson","source_file":"binding/binding_test.go","source_location":"L210"},{"node_id":"binding_binding_test_testbindingxml","source_file":"binding/binding_test.go","source_location":"L483"},{"node_id":"binding_binding_test_testbindingyaml","source_file":"binding/binding_test.go","source_location":"L497"},{"node_id":"binding_binding_test_testbodybinding","source_file":"binding/binding_test.go","source_location":"L1238"}]

## Community 42: Binding URI interface and URI binding implementation

Defines the BindingUri interface and uriBinding implementation, including their Name methods and dispatch between them.

Evidence: [{"node_id":"binding_bindinguri","source_file":"binding/binding.go","source_location":"L41"},{"node_id":"binding_uribinding","source_file":"binding/uri.go","source_location":"L7"},{"node_id":"binding_bindinguri_name","source_file":"binding/binding.go","source_location":"L42"},{"node_id":"binding_uribinding_name","source_file":"binding/uri.go","source_location":"L9"}]

## Community 43: XML response renderer

Implements XML rendering and content-type writing, using the Go encoding/xml package.

Evidence: [{"node_id":"render_xml","source_file":"render/xml.go","source_location":"L13"},{"node_id":"render_xml_render","source_file":"render/xml.go","source_location":"L20"},{"node_id":"render_xml_writecontenttype","source_file":"render/xml.go","source_location":"L26"},{"node_id":"go_pkg_encoding_xml","source_file":"","source_location":null}]

## Community 44: YAML response renderer

Implements YAML rendering and content-type writing, using the YAML v2 package.

Evidence: [{"node_id":"render_yaml","source_file":"render/yaml.go","source_location":"L14"},{"node_id":"render_yaml_render","source_file":"render/yaml.go","source_location":"L21"},{"node_id":"render_yaml_writecontenttype","source_file":"render/yaml.go","source_location":"L34"},{"node_id":"go_pkg_gopkg_in_yaml_v2","source_file":"","source_location":null}]

## Community 45: Reader response renderer

Implements rendering from a reader, including content-type and header writing.

Evidence: [{"node_id":"render_reader","source_file":"render/reader.go","source_location":"L14"},{"node_id":"render_reader_render","source_file":"render/reader.go","source_location":"L22"},{"node_id":"render_reader_writecontenttype","source_file":"render/reader.go","source_location":"L31"},{"node_id":"render_reader_writeheaders","source_file":"render/reader.go","source_location":"L36"}]

## Community 46: Failure cases for XML and YAML body binding

Tests failed XML and YAML request-body binding through a shared failure-case helper.

Evidence: [{"node_id":"binding_binding_test_testbindingxmlfail","source_file":"binding/binding_test.go","source_location":"L490"},{"node_id":"binding_binding_test_testbindingyamlfail","source_file":"binding/binding_test.go","source_location":"L504"},{"node_id":"binding_binding_test_testbodybindingfail","source_file":"binding/binding_test.go","source_location":"L1290"}]

## Community 47: Multipart form file handling

Context methods handle retrieving an uploaded multipart file and saving it, using multipart.FileHeader.

Evidence: [{"node_id":"gin_context_formfile","source_file":"context.go","source_location":"L490"},{"node_id":"gin_context_saveuploadedfile","source_file":"context.go","source_location":"L507"},{"node_id":"go_type_mime_multipart_fileheader","source_file":"","source_location":""}]

## Community 48: Binding test hook reader

Defines a test hook with a Read method; the available graph data does not indicate further behavior.

Evidence: [{"node_id":"binding_hook","source_file":"binding/binding_test.go","source_location":"L1322"},{"node_id":"binding_hook_read","source_file":"binding/binding_test.go","source_location":"L1324"}]

## Community 49: Gin module declaration

A sparse community containing the Go module identifier for github.com/gin-gonic/gin; no further responsibilities are visible in the supplied records.

Evidence: [{"node_id":"pkg_github_com_gin_gonic_gin","source_file":"go.mod","source_location":"L1"}]

## Community 5: Request binding, form mapping, and validation

Implements binding support for URI and form data, reflecting over struct fields to convert values into appropriate Go types. It also provides the default struct validator and tests validation behavior for primitives, nested structs, pointers, and custom validation.

Evidence: [{"node_id":"binding_form_mapping_mapformbytag","source_file":"binding/form_mapping.go","source_location":"L29"},{"node_id":"binding_form_mapping_setwithpropertype","source_file":"binding/form_mapping.go","source_location":"L134"},{"node_id":"binding_uribinding_binduri","source_file":"binding/uri.go","source_location":"L13"},{"node_id":"binding_defaultvalidator_validatestruct","source_file":"binding/default_validator.go","source_location":"L22"},{"node_id":"binding_validate_test_testvalidateprimitives","source_file":"binding/validate_test.go","source_location":"L175"}]

## Community 6: Gin request Context and request/response helpers

Defines the central Context type and its methods for request data access, parameter storage, content binding, cookies and files, abort/status handling, accepted formats, and context copying. Includes related handler and context-copy tests.

Evidence: [{"node_id":"gin_context","source_file":"context.go","source_location":"L43"},{"node_id":"gin_context_bindjson","source_file":"context.go","source_location":"L538"},{"node_id":"gin_context_shouldbindwith","source_file":"context.go","source_location":"L622"},{"node_id":"gin_context_copy","source_file":"context.go","source_location":"L80"},{"node_id":"githubapi_test_testracecontextcopy","source_file":"githubapi_test.go","source_location":"L349"}]

## Community 7: Gin Core and Request Binding

Combines Gin's core framework and configuration with request binding for body and parameter formats, plus default struct validation. The sparse structural view also indicates broad connections to routing-related code, tests, and utilities; these secondary responsibilities are retained cautiously.

Evidence: [{"node_id":"binding_binding_go_binding_binding","source_file":"binding/binding.go","source_location":"L27"},{"node_id":"binding_structvalidator","source_file":"binding/binding.go","source_location":"L50"},{"node_id":"binding_form","source_file":"binding/form.go","source_location":"L1"},{"node_id":"binding_json","source_file":"binding/json.go","source_location":"L1"},{"node_id":"binding_msgpack","source_file":"binding/msgpack.go","source_location":"L1"}]

## Community 8: Router and Route Behavior Tests

Tests exercise Gin engine and route behavior, including router groups, HTTP methods, redirects, path parameters, static files, and not-found or method-not-allowed cases. They use shared request helpers and Gin engine construction; related tests also cover context re-entry and middleware binding.

Evidence: [{"node_id":"routergroup_test_testroutergroupbasic","source_file":"routergroup_test.go","source_location":"L18"},{"node_id":"routergroup_test_testroutergrouppipeline","source_file":"routergroup_test.go","source_location":"L153"},{"node_id":"routes_test_performrequest","source_file":"routes_test.go","source_location":"L24"},{"node_id":"routes_test_testrouteparamsbyname","source_file":"routes_test.go","source_location":"L228"},{"node_id":"routes_test_testroutestaticfile","source_file":"routes_test.go","source_location":"L261"}]

## Community 9: Gin Errors and Generated Protobuf Test Types

Contains Gin error and error-list types with methods for type and metadata setting, filtering, formatting, and JSON encoding. It also includes generated protobuf example enums and messages with accessors and serialization-related methods, along with an error-slice test.

Evidence: [{"node_id":"gin_error","source_file":"errors.go","source_location":"L34"},{"node_id":"gin_errormsgs","source_file":"errors.go","source_location":"L40"},{"node_id":"gin_errortype","source_file":"errors.go","source_location":"L16"},{"node_id":"protoexample_foo","source_file":"testdata/protoexample/test.pb.go","source_location":"L23"},{"node_id":"errors_test_testerrorslice","source_file":"errors_test.go","source_location":"L66"}]

---

# Original Graphify report (unmodified context)

# Graph Report - gin  (2026-11-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1116 nodes · 3177 edges · 50 communities (37 shown, 13 thin omitted)
- Extraction: 78% EXTRACTED · 22% INFERRED · 0% AMBIGUOUS · INFERRED: 690 edges (avg confidence: 0.84)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `70a0aba3`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 11
- Community 12
- Community 13
- Community 14
- Community 15
- Community 16
- Community 17
- Community 18
- Community 19
- Community 20
- Community 21
- Community 22
- Community 23
- Community 24
- Community 25
- Community 26
- Community 27
- Community 28
- Community 29
- Community 30
- Community 31
- Community 32
- Community 33
- Community 35
- Community 36
- Community 37
- Community 40
- Community 41
- Community 42
- Community 43
- Community 44
- Community 45
- Community 46
- Community 48
- Community 49

## God Nodes (most connected - your core abstractions)
1. `Context` - 117 edges
2. `CreateTestContext()` - 108 edges
3. `New()` - 101 edges
4. `performRequest()` - 51 edges
5. `IRoutes` - 45 edges
6. `Engine` - 38 edges
7. `Binding` - 37 edges
8. `RouterGroup` - 32 edges
9. `Render` - 29 edges
10. `requestWithBody()` - 29 edges

## Surprising Connections (you probably didn't know these)
- `Engine` --references--> `Delims`  [EXTRACTED]
  gin.go → render/html.go
- `Engine` --references--> `HTMLRender`  [EXTRACTED]
  gin.go → render/html.go
- `engine()` --references--> `Engine`  [EXTRACTED]
  ginS/gins.go → gin.go
- `engine()` --calls--> `Default()`  [EXTRACTED]
  ginS/gins.go → gin.go
- `init()` --calls--> `SetMode()`  [INFERRED]
  response_writer_test.go → mode.go

## Import Cycles
- None detected.

## Communities (50 total, 13 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.05
Nodes (102): TestContextRenderPureJSON(), TestContextAbortWithError(), TestContextAbortWithStatus(), TestContextAbortWithStatusJSON(), TestContextAutoBindJSON(), TestContextAutoShouldBindJSON(), TestContextBadAutoBind(), TestContextBadAutoShouldBind() (+94 more)

### Community 1 - "Community 1"
Cohesion: 0.05
Nodes (54): debugPrint(), debugPrintError(), debugPrintLoadTemplate(), debugPrintRoute(), debugPrintWARNINGDefault(), debugPrintWARNINGNew(), debugPrintWARNINGSetHTMLTemplate(), getMinVer() (+46 more)

### Community 2 - "Community 2"
Cohesion: 0.06
Nodes (34): Dir(), IRouter, neuteredReaddirFile, onlyfilesFS, Any(), DELETE(), engine(), GET() (+26 more)

### Community 3 - "Community 3"
Cohesion: 0.04
Nodes (57): createDefaultFormPostRequest(), createFormMultipartRequest(), createFormMultipartRequestForMap(), createFormPostRequest(), createFormPostRequestForMapFail(), TestBindingDefaultValueFormPost(), TestBindingForm(), TestBindingForm2() (+49 more)

### Community 4 - "Community 4"
Cohesion: 0.10
Nodes (33): HandlersChain, methodTree, methodTrees, node, nodeType, Param, Params, redirectFixedPath() (+25 more)

### Community 5 - "Community 5"
Cohesion: 0.09
Nodes (28): validate(), defaultValidator, head(), mapFormByTag(), mapping(), mapUri(), setBoolField(), setFloatField() (+20 more)

### Community 6 - "Community 6"
Cohesion: 0.07
Nodes (7): handlerNameTest(), handlerNameTest2(), Context, handlerTest1(), handlerTest2(), readWriteKeys(), TestRaceContextCopy()

### Community 7 - "Community 7"
Cohesion: 0.16
Nodes (9): msgPackBody(), TestBindingBody(), Binding, structName, StructValidator, EnableJsonDecoderUseNumber(), Mode(), TestEnableJsonDecoderUseNumber() (+1 more)

### Community 8 - "Community 8"
Cohesion: 0.11
Nodes (37): header, New(), TestEngineHandleContext(), TestEngineHandleContextManyReEntries(), init(), performRequestInGroup(), TestRouterGroupBadMethod(), TestRouterGroupBasic() (+29 more)

### Community 9 - "Community 9"
Cohesion: 0.06
Nodes (7): TestErrorSlice(), Error, errorMsgs, ErrorType, FOO, Test, Test_OptionalGroup

### Community 10 - "Community 10"
Cohesion: 0.09
Nodes (9): responseWriter, responseWriterBase, init(), TestResponseWriterFlush(), TestResponseWriterHijack(), TestResponseWriterReset(), TestResponseWriterWrite(), TestResponseWriterWriteHeader() (+1 more)

### Community 11 - "Community 11"
Cohesion: 0.11
Nodes (23): HandlerFunc, LogFormatter, LoggerConfig, DisableConsoleColor(), ErrorLogger(), ErrorLoggerT(), ForceConsoleColor(), Logger() (+15 more)

### Community 12 - "Community 12"
Cohesion: 0.12
Nodes (12): TestPanicRender, AsciiJSON, IndentedJSON, JSON, WriteJSON(), JsonpJSON, MsgPack, WriteMsgPack() (+4 more)

### Community 13 - "Community 13"
Cohesion: 0.09
Nodes (15): Default(), TestBindingDefault(), bindTestStruct, testStruct, assert1(), Bind(), filterFlags(), joinPaths() (+7 more)

### Community 14 - "Community 14"
Cohesion: 0.08
Nodes (25): fail, TestRenderAsciiJSON(), TestRenderAsciiJSONFail(), TestRenderData(), TestRenderHTMLDebugFiles(), TestRenderHTMLDebugGlob(), TestRenderHTMLDebugPanics(), TestRenderIndentedJSON() (+17 more)

### Community 15 - "Community 15"
Cohesion: 0.15
Nodes (16): authorizationHeader(), BasicAuth(), BasicAuthForRealm(), processAccounts(), secureCompare(), TestBasicAuth(), TestBasicAuth401(), TestBasicAuth401WithCustomRealm() (+8 more)

### Community 16 - "Community 16"
Cohesion: 0.13
Nodes (12): createFormMultipartRequestForMapFail(), createFormPostRequestForMap(), TestBindingFormMultipartForMapFail(), TestBindingFormPostForMap(), TestCanSet(), BenchmarkMapFormFull(), BenchmarkMapFormName(), mapForm() (+4 more)

### Community 17 - "Community 17"
Cohesion: 0.12
Nodes (22): TestBindingBodyProto(), requestWithBody(), TestBindingFormForTime(), TestBindingFormForTime2(), TestBindingFormForType(), TestBindingFormInvalidName(), TestBindingFormInvalidName2(), TestBindingQueryBoolFail() (+14 more)

### Community 18 - "Community 18"
Cohesion: 0.10
Nodes (4): bodyAllowedForStatus(), Negotiate, chooseData(), TestChooseData()

### Community 19 - "Community 19"
Cohesion: 0.10
Nodes (20): after_success, before_install, git, depth, go_import_path, env, go, install (+12 more)

### Community 20 - "Community 20"
Cohesion: 0.12
Nodes (8): BindingBody, decodeJSON(), jsonBinding, decodeMsgPack(), msgpackBinding, protobufBinding, decodeXML(), xmlBinding

### Community 21 - "Community 21"
Cohesion: 0.11
Nodes (14): TestBindingJSONUseNumber(), TestBindingJSONUseNumber2(), TestBindingMsgPack(), TestBindingProtoBuf(), TestBindingProtoBufFail(), testBodyBindingUseNumber(), testBodyBindingUseNumber2(), testMsgPackBodyBinding() (+6 more)

### Community 22 - "Community 22"
Cohesion: 0.15
Nodes (5): Data, ProtoBuf, Redirect, TestRenderPureJSON(), TestRenderRedirect()

### Community 23 - "Community 23"
Cohesion: 0.31
Nodes (16): Benchmark404(), Benchmark404Many(), Benchmark5Params(), BenchmarkLoggerMiddleware(), BenchmarkManyHandlers(), BenchmarkManyRoutesFist(), BenchmarkManyRoutesLast(), BenchmarkOneRoute() (+8 more)

### Community 24 - "Community 24"
Cohesion: 0.17
Nodes (11): TestErrorLogger(), TestMiddlewareAbort(), TestMiddlewareAbortHandlersChainAndNext(), TestMiddlewareFailHandlersChain(), TestMiddlewareGeneralCase(), TestMiddlewareNoMethodDisabled(), TestMiddlewareNoMethodEnabled(), TestMiddlewareNoRoute() (+3 more)

### Community 25 - "Community 25"
Cohesion: 0.17
Nodes (13): TestBadFileDescriptor(), TestBadUnixSocket(), TestConcurrentHandleContext(), TestFileDescriptor(), testGetRequestHandler(), testRequest(), TestRunEmpty(), TestRunEmptyWithEnv() (+5 more)

### Community 26 - "Community 26"
Cohesion: 0.24
Nodes (9): HTML, Delims, HTMLRender, HTMLDebug, HTMLProduction, Render, TestRenderHTMLTemplate(), TestRenderHTMLTemplateEmptyName() (+1 more)

### Community 27 - "Community 27"
Cohesion: 0.25
Nodes (10): route, BenchmarkGithub(), BenchmarkParallelGithub(), BenchmarkParallelGithubDefault(), exampleFromPath(), githubConfigRouter(), TestBindUri(), TestBindUriError() (+2 more)

### Community 28 - "Community 28"
Cohesion: 0.17
Nodes (7): FooBarStructForTimeType, FooStructForTimeTypeFailFormat, FooStructForTimeTypeFailLocation, FooStructForTimeTypeNotFormat, structFull, LogFormatterParams, formatAsDate()

### Community 29 - "Community 29"
Cohesion: 0.23
Nodes (9): function(), RecoveryWithWriter(), source(), stack(), TestFunction(), TestPanicInHandler(), TestPanicWithAbort(), TestSource() (+1 more)

### Community 31 - "Community 31"
Cohesion: 0.22
Nodes (5): CreateTestResponseRecorder(), TestContextResetInHandler(), TestContextStream(), TestContextStreamWithClientGone(), TestResponseRecorder

### Community 32 - "Community 32"
Cohesion: 0.33
Nodes (3): H, xmlmap, TestMarshalXMLforH()

### Community 33 - "Community 33"
Cohesion: 0.33
Nodes (5): coverage, notify, url, default, gitter

### Community 37 - "Community 37"
Cohesion: 0.40
Nodes (5): formPostRequest(), TestBindingSliceDefault(), TestBindingStructField(), TestBindingTimeDuration(), TestBindingUnknownTypeChan()

### Community 40 - "Community 40"
Cohesion: 0.40
Nodes (3): TestWrap(), WrapF(), WrapH()

### Community 41 - "Community 41"
Cohesion: 0.50
Nodes (4): TestBindingJSON(), TestBindingXML(), TestBindingYAML(), testBodyBinding()

### Community 46 - "Community 46"
Cohesion: 0.67
Nodes (3): TestBindingXMLFail(), TestBindingYAMLFail(), testBodyBindingFail()

## Knowledge Gaps
- **1 isolated node(s):** `github.com/gin-gonic/gin`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 127 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Context` connect `Community 6` to `Community 0`, `Community 1`, `Community 4`, `Community 7`, `Community 8`, `Community 9`, `Community 10`, `Community 11`, `Community 13`, `Community 15`, `Community 16`, `Community 18`, `Community 20`, `Community 24`, `Community 27`, `Community 28`, `Community 31`, `Community 34`, `Community 35`, `Community 38`, `Community 39`, `Community 47`?**
  _High betweenness centrality (0.171) - this node is a cross-community bridge._
- **Are the 104 inferred relationships involving `CreateTestContext()` (e.g. with `TestContextRenderPureJSON()` and `TestContextAbortWithError()`) actually correct?**
  _`CreateTestContext()` has 104 INFERRED edges - model-reasoned connections that need verification._
- **What connects `github.com/gin-gonic/gin` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.053728661275831084 - nodes in this community are weakly interconnected._
- **Why does `Binding` connect `Community 7` to `Community 0`, `Community 5`, `Community 6`, `Community 41`, `Community 42`, `Community 13`, `Community 46`, `Community 16`, `Community 20`, `Community 21`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Are the 98 inferred relationships involving `New()` (e.g. with `TestBasicAuth401()` and `TestBasicAuth401WithCustomRealm()`) actually correct?**
  _`New()` has 98 INFERRED edges - model-reasoned connections that need verification._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.051425213047311194 - nodes in this community are weakly interconnected._