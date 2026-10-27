# AI短剧全流程编剧与提示词实战框架：从古典戏剧力学到竖屏爆款工业化

> **核心导读**：  
> 为什么绝大多数用 AI 写的短剧“味同嚼蜡、毫无情绪波澜”？因为市面上的通用提示词只让 AI “写故事”，而没有教会 AI “戏剧动力学”与“短剧算法留存律”。  
> 本框架将**曹禺《雷雨》的高压密室冲突、莎士比亚《麦克白/奥赛罗》的信息差与欲望升级、老舍《茶馆》的单场景快节奏群像调度、以及卓别林的视觉肢体反差**，降维熔炼为现代 AI 竖屏短剧的“黄金编剧管线与 Prompt 工业级标准”。

---

## 目录
1. [短剧底层算法律：秒级留存与情绪推背感](#一短剧底层算法律秒级留存与情绪推背感)
2. [经典戏剧力学向短剧的降维映射总表](#二经典戏剧力学向短剧的降维映射总表)
3. [AI 短剧 90秒单集“黄金节奏切片模型”](#三ai短剧90秒单集黄金节奏切片模型)
4. [全套工业级 AI 编剧 Prompt 提示词模版库](#四全套工业级ai编剧prompt提示词模版库)
   - [Prompt 1：高概念设定与人物反差人设立项器](#prompt-1高概念设定与人物反差人设立项器)
   - [Prompt 2：30集/80集分集卡点大纲生成器](#prompt-230集80集分集卡点大纲生成器)
   - [Prompt 3：90秒单集逐镜头视听剧本生成器](#prompt-390秒单集逐镜头视听剧本生成器)
   - [Prompt 4：剧本直转 AI 视频分镜 Prompt（可灵/Sora/Runway/海螺）](#prompt-4剧本直转ai视频分镜prompt可灵sorarunway海螺)
5. [实战 One-Shot 范例：新编《雷雨·绝命继承》第 1 集视听剧本](#五实战one-shot范例新编雷雨绝命继承第1集视听剧本)

---

## 一、短剧底层算法律：秒级留存与情绪推背感

与传统 120 分钟院线电影或舞台剧不同，竖屏微短剧（Short Drama）受短视频平台滑屏推荐算法严格支配：

```
                【竖屏微短剧算法生死线】
0s ───[3秒黄金钩子]───> 15s ───[极致情绪打压]───> 45s ───[反击/身份裂变]───> 80s ───[绝命卡点Cliffhanger]
 │                      │                        │                        │
 观众拇指悬停在屏幕上   观众建立同理心与愤怒     产生爽感代偿与多巴胺     必须产生“不看下一集睡不着”的
 (完播率与停留率核心)   (情绪沉浸感)             (情绪宣泄)               充值/自动播放动力
```

- **3秒黄金钩子（Hook）**：决不能从“从前有一座山”慢条斯理展开，开场必须是**动作的高潮瞬间、道具的视觉奇观、或者极度反常的伦理对峙**。
- **情绪推背感（Emotional Escalation）**：主角的每一个小胜利，必须立刻引来反派更残暴的反扑；绝不能让观众的情绪松弛超过 10 秒。
- **信息差博弈（Dramatic Irony）**：观众永远比剧中的反派先知道主角的真实身份（降维马甲），观众在等待反派“被打脸”的心理预期中获得最高快感。
- **断崖式卡点（Cliffhanger）**：每集结尾必须停在**刀悬在头顶、巴掌甩在半空、门被踹开、亲子鉴定书翻到最后一页、或者枪声响起的瞬间**。

---

## 二、经典戏剧力学向短剧的降维映射总表

| 经典戏剧大师 | 核心戏剧力学 | AI 短剧中的直接实战应用 |
| :--- | :--- | :--- |
| **曹禺《雷雨》** | **密室高压锅、身世伦理原罪、暴雨环境烘托** | 豪门寿宴/婚礼现场/灵堂对峙；保洁母亲与千亿总裁儿子的身世对撞；窗外雷雨闪电配合巴掌落地。 |
| **莎士比亚《哈姆雷特》** | **延宕复仇、捕鼠机请君入瓮（戏中戏）** | 主角佯装破产/痴傻，在反派最得意的签约大典上，突然切播反派受贿监控大屏。 |
| **莎士比亚《麦克白》** | **女巫预言、欲望升级、心理恐慌外化** | 觉醒系统/重生金手指；一步错步步错的恶毒女二；特写镜头放大反派心虚擦汗与幻觉。 |
| **老舍《茶馆》** | **微缩据点流动群像、京味反讽、时代金句** | 深夜大排档/老弄堂/总裁办公室前台；社会各阶层牛鬼蛇神轮番登场；表面客套背地捅刀的潜台词对白。 |
| **卓别林《摩登时代》** | **道具物理互动、人机对抗、视觉肢体失控** | 咖啡机爆炸泼溅反派裙摆；保洁拖把不偏不倚绊倒恶少；主角慌乱中用夸张假动作掩盖身份马甲。 |

---

## 三、AI 短剧 90秒单集“黄金节奏切片模型”

为单集 80-100 秒的剧本划定严格的时间节拍器（Pacing Metronome）：

```
[00:00 - 00:05] 爆点抓手（视觉/听觉震撼，打破平衡，直接切入核心危机）
[00:05 - 00:20] 施压与羞辱（反派占据道德/权力高地，对主角或主角珍视之人进行极限碾压）
[00:20 - 00:35] 潜伏与反抗（主角不卑不亢，眼神微表情变化，暗藏伏笔，情绪蓄水池蓄满）
[00:35 - 00:55] 突转裂变（第一层反转：关键人物入场、神秘电话响起、信物暴露或第一声清脆掌掴）
[00:55 - 00:75] 情绪高潮（爽点释放：反派气焰受挫，全场震惊，戏剧地位瞬间逆转）
[00:75 - 00:90] 终极卡点（突发更大危机 / 终极秘密即将揭开的半秒切黑）
```

---

## 四、全套工业级 AI 编剧 Prompt 提示词模版库

### Prompt 1：高概念设定与人物反差人设立项器
```markdown
【Role】你是一名打造过百部千万级消耗爆款短剧的总编剧，同时深谙曹禺、莎士比亚戏剧冲突结构。
【Task】请根据我提供的主题灵感【{{主题/题材}}】，设计一个具备极强吸睛力和市场竞争力的短剧高概念立项方案。
【Requirements】
1. 一句话 Logline：【极致反差人设】+【不可思议的前史秘密】+【极限压迫情境】+【终极复仇/挽救目标】。
2. 戏剧三角对立模型：
   - 主角（Protagonist）：显性极度卑微，隐性拥有摧毁全局的终极能力/身份（马甲）。
   - 主反派（Antagonist）：极度傲慢、贪婪，且与主角拥有血缘/婚姻等撕扯不开的伦理羁绊。
   - 摇摆白月光/催化剂（Catalyst）：推动戏剧冲突不可逆转的关键信物或受难者（如生重病的母亲、纯洁的妹妹、被夺走的祖传印章）。
3. 核心信息差设计：写清楚“观众知道什么”、“主角知道什么”、“反派误以为是什么”。
```

---

### Prompt 2：30集/80集分集卡点大纲生成器
```markdown
【Role】短剧节奏总控架构师。
【Task】为短剧项目《{{剧名}}》生成前 10 集（每集 90 秒）的高密度推进大纲。
【Rules】
1. 严禁平铺直叙，每集必须包含【1个核心事件】+【1次情绪逆转】+【1个致命卡点】。
2. 严格遵循“弗莱塔克金字塔”在微观层面的持续升级：
   - 第 1 集：入局即死局，建立绝对危机与身份悬念。
   - 第 2-3 集：反派步步紧逼，主角暗中布局（捕鼠机效应）。
   - 第 4-5 集：第一波小高潮打脸（反派跟班落马，揭露冰山一角）。
   - 第 6-8 集：幕后黑手下场，引入《雷雨》式错位修罗场。
   - 第 9-10 集：身份即将彻底大白时的断崖毁灭危机。
3. 请按以下表格输出：
| 集数 | 核心事件（冲突场景） | 情绪价值（虐/爽/惊） | 结尾生死卡点（Cliffhanger） |
```

---

### Prompt 3：90秒单集逐镜头视听剧本生成器
```markdown
【Role】短剧导演与视听编剧。
【Task】根据大纲编写第【{{集数}}】集的标准生产剧本。
【Script Format】
- 单集时长：约 80-90 秒。
- 格式规范：必须采用专业视听分镜表格式（镜头号、景别/运镜、画面动作与微表情、台词/潜台词、音效/BGM）。
- 镜头指令词：使用导演专业术语（如：极特写/推镜头/反打/主观视角/降格慢动）。
- 对白法则：台词精炼如匕首，字字见血，必须标注【潜台词】与【表演情绪】。
```

---

### Prompt 4：剧本直转 AI 视频分镜 Prompt（可灵/Sora/Runway/海螺）
```markdown
【Role】AI 视频生成 Prompt 专家（精通 Midjourney、Kling 可灵 1.5/2.0、Runway Gen-3、Sora、Hailuo）。
【Task】将剧本中的关键分镜头转化为 AI 视频生成大模型可直接理解的英文提示词。
【Prompt Formula】
[Shot Type & Camera Movement] + [Subject Appearance & Emotional Expression] + [Action Dynamics] + [Environment & Lighting Atmosphere] + [Cinematographic Style & Technical Parameters].
【Example Output】:
"Cinematic close-up, slow push in. A tear falls down the bruised cheek of a 20-year-old Asian girl dressed in ragged clothes. Her eyes transition from despair to intense icy resolve. Heavy rain pouring in the dark alley, cold blue neon backlight, 35mm film grain, photorealistic, 4k."
```

---

## 五、实战 One-Shot 范例：新编《雷雨·绝命继承》第 1 集视听剧本

### 剧名：《雷雨·绝命继承》
- **概念**：千亿周氏医疗集团暴雨夜发布新药，隐姓埋名二十年的原配之女（鲁侍萍之女原型）端着保洁盘推开宴会大门，竟发现舞台中央受万人膜拜的“神药专利持有者”，是当年亲手拔掉自己母亲呼吸机的前夫。
- **单集时长**：85 秒  
- **核心情绪**：极致冤屈 -> 震撼打压 -> 身份暗线伏笔 -> 绝境卡点

---

### 逐镜头实战剧本

**【00:00 - 00:05】镜 1（特写 - 快速下摇）**
- **景别/运镜**：极特写（ECU），由吊顶华丽的水晶吊灯极速下摇，落在冰冷的大理石地面。
- **画面**：一道惨白闪电撕裂落地窗，雷声轰鸣。一只被泥水浸透的破旧防滑胶鞋，踏入光洁如镜的千亿宴会厅。
- **声音**：【音效】沉闷雷暴声轰鸣，高跟鞋与酒杯碰撞声戛然而止。

**【00:05 - 00:18】镜 2（全景转中景 - 环绕运镜）**
- **景别/运镜**：全景推至中景。
- **画面**：女主角苏清（22岁，面色苍白却脊背挺直，身着粗布保洁制服，双手推着垃圾推车）。主舞台上，千亿财阀大少爷周凌风（身着顶级定制西装）正举杯致辞，身旁依偎着骄横跋扈的豪门假千金周漫漫。
- **对白**：
  - **周凌风**：（得意狂妄）“周氏最新基因药物专利，将为家族带来三千亿估值！在此，我要感谢我的未婚妻漫漫——”
  - **苏清**：（停下推车，低沉沙哑）“周少爷，盗窃我生母的遗作，你睡得安稳吗？”

**【00:18 - 00:35】镜 3（正反打特写 - 情绪压迫）**
- **景别/运镜**：中近景（MCU）正打周凌风，反打苏清。
- **画面**：全场哗然，记者闪光灯狂闪。周漫漫踩着十厘米红底高跟鞋狂怒冲下台，一把将红酒泼在苏清脸上。
- **对白**：
  - **周漫漫**：（尖酸狞笑）“哪里来的臭叫花子？也不撒泡尿照照自己！来人，给我把她的双手打断，扔进护城河喂鱼！”
  - **苏清**：（任由红酒顺着白皙脸颊滴落，眼神冷冽如刀，一眨不眨）“你可以泼我十杯。但今晚零点，这份专利背后的基因缺陷一旦爆发，周家全族，将死无葬身之地。”

**【00:35 - 00:55】镜 4（低角度仰拍 - 权力打压）**
- **景别/运镜**：Low-angle（仰拍）。
- **画面**：周凌风缓步走下台阶，居高临下蔑视苏清，用脚尖狠狠碾住苏清推车上的工具箱。
- **对白**：
  - **周凌风**：（附耳低语，眼神狠毒）“苏清，二十年前你母亲斗不过我爸，二十年后，你不过是踩死的一只蚂蚁。跪下，把地上的酒舔干净，我赏你母亲一块墓地。”
  - **苏清**：（嘴角突然扬起一抹诡异冷笑）“是吗？那你摸摸你的后颈，是不是已经开始长出黑色斑纹了？”

**【00:55 - 00:75】镜 5（极特写微表情与视觉反差）**
- **景别/运镜**：周凌风面部大特写 -> 极速横移至后颈。
- **画面**：周凌风脸色剧变，伸手一摸，手指剧烈颤抖，果然摸到一块铜钱大小的紫黑溃烂！全场保镖面面相觑，不敢上前。
- **声音**：【BGM】低沉压抑的大提琴弦乐骤然拔高，尖锐心跳声加速。

**【00:75 - 00:85】镜 6（大门轰然踹开 - 终极卡点）**
- **景别/运镜**：大景深长焦，宴会厅厚重大门被轰然推开！
- **画面**：暴雨倾盆的夜幕下，十二辆黑色防弹劳斯莱斯封锁庄园，一名身披黑色风衣、白发苍苍却威严骇人的老者（周氏真正隐退创办人，二十年前被宣判脑死亡的老太爷）在百名黑衣死士簇拥下踏入！
- **对白**：
  - **老太爷**：（拐杖震碎地砖，雷霆怒喝）“谁敢动我周家唯一的嫡长孙女？！”
- **画面处理**：周凌风手里的红酒杯失手砸碎在地上，苏清缓缓转头，窗外惊雷炸响，惨白电光照亮全场所有人石化的面孔！
- **【卡点黑屏】出字幕：“第一集 完 —— 立即播放第2集”**

---

### 配套 AI 视频生成 Prompt（供 Kling / Runway / Sora 直出）

```markdown
【Shot 1 - 暴雨夜踏入豪门】
Prompt: Cinematic vertical video (9:16 aspect ratio). Extreme low angle shot of an old muddy worn-out boot stepping onto an ultra-luxurious polished marble floor inside a grandiose billionaire banquet hall. Lightning flashes through massive French glass windows outside with violent storm rain. Sharp reflections, atmospheric volumetric haze, cold blue and warm gold contrast lighting, 8k resolution, cinematic color grading, shot on Arri Alexa.

【Shot 3 - 红酒泼面冷笑】
Prompt: Cinematic medium close-up, vertical 9:16. A beautiful 20-year-old pale Asian girl in a drab gray janitor uniform gets red wine splashed violently across her face. Red wine drips down her porcelain skin and eyelashes. Her eyes remain fiercely cold, unblinking, showing lethal determination and contempt without flinching. Wet hair strands sticking to face, dramatic chiaroscuro rim lighting, high-speed camera slow motion, emotional intensity, photorealistic.

【Shot 6 - 老太爷暴雨登场卡点】
Prompt: Epic cinematic wide angle shot, vertical 9:16. The massive oak doors of a luxurious ballroom are kicked open. In the background, heavy torrential thunderstorm rain pours under black sky. A powerful 70-year-old aristocratic grandfather in a long black trench coat steps in, holding a dragon-head walking stick, flanked by dozens of elite bodyguards in black suits holding umbrellas. Backlit by thunderstorm lightning, dust particles in air, jaw-dropping authority, film grain, photorealistic.
```
