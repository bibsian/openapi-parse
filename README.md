# Openapi-parse
Modules to parse openapi yml file to create service interaction diagrams from APIs. 

Will output multiple graphics including a .mmd file mermaid file. You can visualize your mermaid graph here: https://mermaid.ai/play.

Use the commands below to run the modules:

``` bash
#### Run with default fixtures
uv run python visualize_graph.py

#### Custom fixtures directory
uv run python visualize_graph.py --fixtures-dir path/to/yamls

#### Custom output directory  
uv run python visualize_graph.py --output-dir outputs
```
This repo was created with the help of bmad and opencode.
