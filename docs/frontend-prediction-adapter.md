# Front-end prediction adapter

The Streamlit review flow calls a small prediction-client interface. The mock
provider returns a fixed, clearly labelled sample so upload, result display,
correction, acceptance, and rejection can be exercised without model weights.
The local provider adapts the existing `MeterReadingPipeline` and returns the
same `Reading` type.

The mock result (`00427`) is illustrative only. It must not be used for model
evaluation, reported as an actual meter reading, or presented as measured
confidence.

The HTTP route, request fields, response fields, and confidence semantics are
still pending the team's agreement in issue #13. These adapters define only the
front end's current needs; they do not establish or imply an agreed backend API
contract. Once that contract is published, an HTTP provider can implement the
same interface without changing the review widgets.
