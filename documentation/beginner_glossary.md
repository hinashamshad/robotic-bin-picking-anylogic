# Beginner glossary for the project

| Term | Plain-language meaning | Example in this project |
|---|---|---|
| Robotic bin picking | A robot takes a randomly placed product from a storage tote. | The UR5e picks one item from a SKU tote and places it in an order tote. |
| SKU | Stock Keeping Unit: a product type tracked in inventory. | One SKU tote contains the same product type. |
| Warehouse automation | Machines and software move, store, identify, or pick goods. | Conveyors move totes while a robot picks requested items. |
| 3D vision / object detection | A camera measures a scene and finds objects or grasp points. | Pickit M-HD2 scans the tote and estimates which item can be picked. |
| Adaptive detection time | Choosing how long the camera searches, balancing speed and finding a usable grasp. | A fast scan may take less time but can find fewer usable items than a slow scan. |
| Two-finger gripper | An end-effector that grasps an item by closing two opposing fingers. | The Robotiq FT-85 is the paper's parallel two-finger gripper. |
| Soft gripper | A flexible end-effector that conforms to an object's shape. | The mGrip P2 is a flexible two-finger gripper. |
| Vacuum gripper | An end-effector that holds an object using suction. | The EPick uses vacuum to grip a suitable surface. |
| UR5e manipulator | A six-axis collaborative robot arm made by Universal Robots. | It moves a chosen gripper between tote, TES, and order tote. |
| TES | Tool Exchange System; a station where the robot changes grippers. | The paper uses a 10-second exchange time. |
| Conveyor | A powered path that transports items or totes between stations. | The model represents SKU and order-tote movement as flows. |
| AS/RS | Automated Storage and Retrieval System; automated storage that delivers totes. | The paper assumes SKU totes are available and does not simulate AS/RS operations. |
| Order preparation / order picking | Collecting the requested products for an order. | Successful picks are placed into an order tote until the order is complete. |
| Discrete-event simulation | A model whose state changes when events happen, such as an arrival or a completed service. | A tote arrives, waits for the robot, is processed, then exits. |
| Process flow | A visual chain of blocks describing movement and service. | Source → queue → delay → sink is the current structural starter. |
| Queue / waiting time | A line of entities waiting for a resource or process. | Totes can wait while the single robot is busy. |
| Resource utilization | The share of simulated time that a resource is busy. | Robot utilization = busy time ÷ total observed time. |
| Throughput | The number of completed orders or picks per unit time. | Report completed orders per simulated hour, with the denominator defined. |
| Cycle time | Elapsed time for one defined service cycle. | State clearly whether the measure starts at detection or at tote arrival. |
| Replication | One independent repetition of an experiment, usually with a different random seed. | Several replications help show whether a scenario difference is stable. |
| Process optimization | Choosing inputs or rules to improve a stated objective. | Compare minimizing detection time with minimizing gripper exchanges. |

## The project's two strategy rules

- **Detection-time minimization:** choose the compatible option with the shortest expected detection time. This may lead to more gripper exchanges.
- **Exchange minimization:** prefer a compatible gripper that is already mounted when the added detection time is acceptable. This may reduce exchanges.

These are strategy descriptions, not proof that either is always best. The published table has mixed indicators, and the complete laboratory input data is unavailable, so the student model must define assumptions before comparison.
