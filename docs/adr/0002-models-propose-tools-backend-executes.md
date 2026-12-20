# Models propose tool calls and the backend executes them

Models may plan, interpret results and propose calls only to registered tools; they never modify the catalog, filesystem or job state directly. The backend validates tool identity, arguments, permissions and execution limits before applying effects, trading some orchestration complexity for security, auditability and provider-independent domain behavior.
