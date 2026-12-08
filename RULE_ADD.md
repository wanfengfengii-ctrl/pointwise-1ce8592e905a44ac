# 课堂补规办理约定

既有课例、发券、实显、对账与关轮 API 见 README.md。补规只针对登记的轮次和学员。原课例及原券照原号查询。

## 办公端请求

| 入口 | JSON 字段 | 办理含义 |
| --- | --- | --- |
| `POST /rule-add` | `round_id`、`learner_id`、`request_id`、`members` | 初次登记，或以原号续办、复领裁决 |
| `POST /rule-status` | `round_id`、`rule_id` | 读取办公端已经获知的状态 |

标识沿用现有的非空字符串约定。`rule_id` 取登记的 `request_id`，在轮次内唯一。`members` 是本课例的样例号数组，按集合比较，至少包含两个不同样例号。初次登记以办公端已有核回为准清点两张旧券。登记后续办仍指这两张券，即使其中一张已有原执核回。已知的原裁决在关轮后也可复领。

两个入口的正常响应都带 `status`、`round_id`、`learner_id`、`rule_id`、`members`。状态值为 `pending`、`active`、`denied`。`pending` 表示办公端尚未核明，`denied` 表示现场裁决时学员已看齐该组，之后按原课例发券。`active` 另带 `receipt`。

生效原执固定 `policy`、`grant_ids` 和 `through_sequence`。`grant_ids` 是登记时的两张旧券号。`through_sequence` 是生效截点之前及当时该轮的最后实显序，尚无实显时为 0。`policy` 为 `fixed` 或 `first_display`。固定口径另用 `retained` 按裁决时每张未终结旧券的券号列出保留样例号，可为空数组。这里的任取允许任一张券最终未用。已终结旧券继续按原终局办理。首次补规被拒绝时可按号复领同一拒绝裁决。

未知轮次、学员或查询号返回 404。字段或成员无效返回 400。登记条件失格、原号异参或同学员另号争用返回 409。业务状态沿用原服务的 HTTP 200 响应约定。补规尚欠核明时，`/seal` 在待核结果中用 `unsettled_rules` 列出欠核补规号，原 `unsettled` 仍列欠核券号。已经签出的关轮原件照常回读。

## 请求样例

`rule_lab.py` 中的 `prepare_vouchers` 可准备 `sat-am` 轮的两张旧券，东券 `east-old` 可选 A 或 X，西券 `west-old` 可选 B 或 Y。固定课例已有解法组 A、B、C。东台首显 A 后，教师可向办公端提交以下补规，再按号查询。

```json
{"round_id":"sat-am","learner_id":"lin","request_id":"am-rule","members":["A","B"]}
```

```json
{"round_id":"sat-am","rule_id":"am-rule"}
```

若补规先于西券 B 首显生效，则西券仍可首显 Y。若 A 和 B 已在补规前实显，补规应返回 `denied`，即使办公端尚未核回 B。

## 本地运行

`.pointwise-runtime.json` 的双端启动入口监听环回地址。`GET /healthz` 由办公端提供。默认启动使用一次性的两份库，指定 `serve_local.py --data-dir <目录>` 可用原库重开。人工分别启动两端时仍可沿用 README.md 的命令。原核验和演示入口分别实际运行回归和课堂业务。`python3 -B rule_lab.py` 用未补规的课堂检验双券样例和一次性失答夹具。夹具可通过 `RuleLab.drop_next_reply` 选择要丢弃的现场 HTTP 成功回复，按路径和响应字段匹配。
