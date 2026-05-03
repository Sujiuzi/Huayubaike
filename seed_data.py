"""Pre-populate the flowers table with common flowers — bilingual with local images."""

import os
import requests

from models import insert_flower, flower_count, get_all_flowers, update_flower
from config import UPLOAD_FOLDER

ENCYCLOPEDIA_DIR = os.path.join(UPLOAD_FOLDER, "encyclopedia")
IMG_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://baike.baidu.com/",
}

# (中文名, 学名, 英文名, 描述, 图片URL, 科属, 产地, 花期, 百科URL, 花语)
FLOWERS = [
    ("玫瑰", "Rosa", "Rose",
     "玫瑰是蔷薇科蔷薇属的多年生木本开花植物，全球有超过三百个原生种和数万个栽培品种。花朵大小形态各异，通常大而艳丽，颜色从白色、黄色到红色均有。多数原生种分布于亚洲，少数分布于欧洲、北美和西北非。玫瑰是世界上最受欢迎的花卉之一，象征爱情与美丽。",
     "https://upload.wikimedia.org/wikipedia/commons/3/3a/Rosa_Precious_platinum.jpg",
     "蔷薇科 Rosaceae", "亚洲、欧洲、北美", "春季至秋季",
     "https://baike.baidu.com/item/玫瑰",
     "爱情、美丽、热恋"),

    ("向日葵", "Helianthus annuus", "Sunflower",
     "向日葵是菊科向日葵属的一年生草本植物，以其大型的雏菊状花盘而闻名。其学名源自希腊语helios（太阳）和anthos（花）。花朵颜色多样，但最常见的是亮黄色花瓣围绕棕色花心，成熟后结满葵花籽。向日葵具有向日性，花盘会随着太阳的移动而转动。",
     "https://upload.wikimedia.org/wikipedia/commons/4/40/Sunflower_sky_backdrop.jpg",
     "菊科 Asteraceae", "北美洲", "夏季",
     "https://baike.baidu.com/item/向日葵",
     "沉默的爱、忠诚、崇拜"),

    ("郁金香", "Tulipa", "Tulip",
     "郁金香是百合科郁金香属的多年生球根花卉。花朵通常大而艳丽，色彩丰富，常见红、粉、黄、白色等。郁金香原产于亚洲和欧洲温带地区，公元10世纪在波斯开始栽培，17世纪荷兰黄金时代引发'郁金香狂热'，成为世界著名花卉。",
     "https://upload.wikimedia.org/wikipedia/commons/6/61/Tulip_-_floriade_canberra.jpg",
     "百合科 Liliaceae", "中亚、土耳其", "春季",
     "https://baike.baidu.com/item/郁金香",
     "爱的宣言、永恒的祝福"),

    ("兰花", "Orchidaceae", "Orchid",
     "兰花是兰科植物的统称，是全球最大的开花植物家族之一，拥有超过两万种。兰花以其两侧对称的花朵和细小的种子而独树一帜，分布于除南极洲以外的各大洲。许多兰花因其美丽的花朵而被栽培观赏，而香草兰的种子荚则是香草香料的来源。",
     "https://upload.wikimedia.org/wikipedia/commons/6/68/Orchidacea.jpg",
     "兰科 Orchidaceae", "全球分布", "全年（因品种而异）",
     "https://baike.baidu.com/item/兰花",
     "高洁、典雅、坚贞不渝"),

    ("荷花", "Nelumbo nucifera", "Lotus",
     "荷花是莲科莲属的水生多年生植物，生长于平静的浅水区域。在佛教和印度教中，荷花是神圣之花，象征纯洁、觉悟与重生。其叶与花浮于水面，出淤泥而不染。荷花种子可存活数百年，目前已知最古老的莲子发芽记录来自一颗1300年前的种子。",
     "https://upload.wikimedia.org/wikipedia/commons/e/ea/Sacred_lotus_Nelumbo_nucifera.jpg",
     "莲科 Nelumbonaceae", "亚洲、澳大利亚", "夏季",
     "https://baike.baidu.com/item/荷花",
     "纯洁、坚贞、出淤泥而不染"),

    ("薰衣草", "Lavandula", "Lavender",
     "薰衣草是唇形科薰衣草属的芳香植物，约有47个物种。原产于旧大陆，从佛得角、加那利群岛到欧洲、地中海、西南亚和印度均有分布。薰衣草因其芬芳的花穗而被广泛种植，用于香水、香皂和芳香疗法，花色从深紫到淡紫均有。",
     "https://upload.wikimedia.org/wikipedia/commons/4/4c/Lavender_flowers.jpg",
     "唇形科 Lamiaceae", "地中海地区", "夏季",
     "https://baike.baidu.com/item/薰衣草",
     "等待爱情、宁静、浪漫"),

    ("樱花", "Prunus serrulata", "Cherry Blossom",
     "樱花是蔷薇科樱属多种树木的花，在日本文化中享有崇高地位。每年春季的赏樱活动（花见）吸引着数百万游客。花朵呈淡粉色至白色，花期极短便飘落，这种转瞬即逝的美成为生命无常的象征。樱花已成为日本文化的标志性符号。",
     "https://upload.wikimedia.org/wikipedia/commons/4/42/Cherry_Blossoms.jpg",
     "蔷薇科 Rosaceae", "东亚", "春季",
     "https://baike.baidu.com/item/樱花",
     "生命之美、纯洁、希望"),

    ("茉莉花", "Jasminum", "Jasmine",
     "茉莉花是木犀科素馨属的灌木和藤本植物，约200种，分布于热带和暖温带地区。茉莉花因其独特芬芳而被广泛栽培。茉莉花茶是中国传统花茶，以绿茶为底、茉莉鲜花窨制而成。茉莉花是巴基斯坦、叙利亚和菲律宾等国的国花。",
     "https://upload.wikimedia.org/wikipedia/commons/2/2f/Jasminum_polyanthum.jpg",
     "木犀科 Oleaceae", "热带欧亚、非洲", "春季至夏季",
     "https://baike.baidu.com/item/茉莉花",
     "忠贞、纯洁、质朴"),

    ("牡丹", "Paeonia", "Peony",
     "牡丹是芍药科芍药属的开花植物，原产于亚洲、欧洲和北美西部。牡丹是中国传统名花，被誉为'花中之王'，象征富贵、荣华和吉祥。芍药属约33种，多年生草本或落叶灌木，花朵大而艳丽，色彩丰富。洛阳和菏泽是中国最著名的牡丹产地。",
     "https://upload.wikimedia.org/wikipedia/commons/f/fd/Paeonia_officinalis_flower.jpg",
     "芍药科 Paeoniaceae", "亚洲、欧洲、北美", "春末至夏初",
     "https://baike.baidu.com/item/牡丹",
     "富贵、吉祥、繁荣昌盛"),

    ("百合", "Lilium", "Lily",
     "百合是百合科百合属的多年生草本植物，拥有鳞茎。花朵通常大而芳香，颜色丰富，包括白色、黄色、橙色、粉色、红色和紫色。百合是世界上最重要的切花之一，广泛用于园艺和花艺设计。在中国文化中，百合象征百年好合、纯洁和吉祥。",
     "https://upload.wikimedia.org/wikipedia/commons/8/87/Lilium_candidum_1.jpg",
     "百合科 Liliaceae", "北半球温带", "夏季",
     "https://baike.baidu.com/item/百合",
     "百年好合、纯洁、高雅"),

    ("雏菊", "Bellis perennis", "Daisy",
     "雏菊是菊科雏菊属的多年生草本植物。花头实际上是由许多小花组成的复合花序，白色舌状花围绕黄色管状花。雏菊的花瓣在黎明开放、黄昏闭合，因此得名'day's eye'。她们象征纯真、纯洁和新的开始。",
     "https://upload.wikimedia.org/wikipedia/commons/d/d5/Bellis_perennis_white_%28NL%29.jpg",
     "菊科 Asteraceae", "欧洲", "春季至秋季",
     "https://baike.baidu.com/item/雏菊",
     "天真、纯洁、深藏心底的爱"),

    ("扶桑花", "Hibiscus rosa-sinensis", "Hibiscus",
     "扶桑花是锦葵科木槿属的常绿灌木，原产于热带亚洲。花朵大而醒目，喇叭形，五瓣或多瓣，颜色从白、粉、红、橙到黄、紫均有。扶桑花终年开花，是热带地区最常见的观赏花卉之一。木槿花茶是风靡全球的花草茶饮品。",
     "https://upload.wikimedia.org/wikipedia/commons/8/86/Hibiscus_rosa-sinensis_flower.jpg",
     "锦葵科 Malvaceae", "热带亚洲", "全年（热带）",
     "https://baike.baidu.com/item/扶桑花",
     "热情、纤细之美、体贴"),

    ("菊花", "Chrysanthemum morifolium", "Chrysanthemum",
     "菊花是菊科菊属的多年生草本植物，原产于东亚。菊花是中国十大名花之一，有'花中隐士'之称，象征高洁、长寿。在日本，菊花是皇室的象征。菊花品种繁多，花型各异，是世界四大切花之一，栽培历史超过2500年。",
     "https://upload.wikimedia.org/wikipedia/commons/e/e6/Chrysanthemum_morifolium.jpg",
     "菊科 Asteraceae", "东亚", "秋季",
     "https://baike.baidu.com/item/菊花",
     "高洁、长寿、隐逸"),

    ("水仙花", "Narcissus", "Daffodil",
     "水仙花是石蒜科水仙属的多年生球根花卉，原产于南欧和北非。花色通常为明黄色或白色，中央有喇叭形的副冠。水仙象征重生和新的开始，是威尔士的国花。每年春节，中国家庭有摆放水仙的习俗，象征吉祥如意。",
     "https://upload.wikimedia.org/wikipedia/commons/4/41/Narcissus_poeticus.jpg",
     "石蒜科 Amaryllidaceae", "欧洲、北非", "春季",
     "https://baike.baidu.com/item/水仙花",
     "吉祥如意、思念、纯洁"),

    ("睡莲", "Nymphaea", "Water Lily",
     "睡莲是睡莲科睡莲属的水生开花植物，分布于全球温带和热带的淡水区域。花朵浮于水面或略高出水，昼开或夜开。法国印象派大师莫奈的著名系列画作《睡莲》完美捕捉了这种水生植物的优美与瞬息之美。睡莲在佛教文化中象征纯洁与涅槃。",
     "https://upload.wikimedia.org/wikipedia/commons/0/0e/Water_lily.jpg",
     "睡莲科 Nymphaeaceae", "全球分布", "夏季",
     "https://baike.baidu.com/item/睡莲",
     "纯洁、涅槃、重生"),

    ("玉兰", "Magnolia grandiflora", "Magnolia",
     "玉兰是木兰科木兰属的大型开花树木，是地球上最古老的被子植物之一，其出现早于蜜蜂的演化。花朵大而芬芳，通常为白色、粉色或紫色。玉兰在全球温带地区被广泛种植作为观赏树。在中国，玉兰象征高洁、纯净，是上海市的市花。",
     "https://upload.wikimedia.org/wikipedia/commons/1/14/Magnolia_grandiflora.jpg",
     "木兰科 Magnoliaceae", "亚洲、美洲", "春季至夏季",
     "https://baike.baidu.com/item/玉兰",
     "高洁、纯净、报恩"),

    ("鸢尾花", "Iris germanica", "Iris",
     "鸢尾花是鸢尾科鸢尾属的多年生草本植物，约有260-300个物种。其名源自希腊语'彩虹'一词，寓意其花色之丰富。鸢尾花是法国王室的象征，鸢尾花形纹章（fleur-de-lis）在欧洲纹章学和艺术中广泛应用。鸢尾花也是常见的高端切花。",
     "https://upload.wikimedia.org/wikipedia/commons/3/3b/Iris_germanica_purple.jpg",
     "鸢尾科 Iridaceae", "北半球温带", "春末至夏初",
     "https://baike.baidu.com/item/鸢尾花",
     "希望、智慧、勇气的象征"),

    ("鸡蛋花", "Plumeria rubra", "Plumeria",
     "鸡蛋花是夹竹桃科鸡蛋花属的落叶灌木或小乔木，原产于中美洲和加勒比地区。花朵芳香浓郁，夜间尤甚，最常见的是白花黄心品种，也有粉、红、黄等多种颜色。鸡蛋花与热带风情紧密相连，是夏威夷、巴厘岛等地的标志性花卉。",
     "https://upload.wikimedia.org/wikipedia/commons/6/6b/Plumeria_rubra_flowers.jpg",
     "夹竹桃科 Apocynaceae", "中美洲、加勒比", "夏季至秋季",
     "https://baike.baidu.com/item/鸡蛋花",
     "希望、新生、单纯的爱"),

    ("蓝铃花", "Hyacinthoides non-scripta", "Bluebell",
     "蓝铃花是春季开花的球根植物，在西欧古老的林地中形成令人惊叹的蓝色花毯。花朵呈钟形，多为深蓝色，偶有白色变异。在英国，蓝铃花是受保护物种，它们的存在往往是古老林地生境的标志。在英国民间传说中，蓝铃花与仙女神话紧密相关。",
     "https://upload.wikimedia.org/wikipedia/commons/a/a8/Hyacinthoides_non-scripta_%28Common_Bluebell%29.jpg",
     "天门冬科 Asparagaceae", "西欧", "春季",
     "https://baike.baidu.com/item/蓝铃花",
     "永恒的爱、谦逊、感恩"),

    ("山茶花", "Camellia japonica", "Camellia",
     "山茶花是山茶科山茶属的常绿灌木或小乔木，原产于东亚。山茶花的花期在冬春之交，是冬季少有的开花植物，被视为'冬日的玫瑰'。中国是山茶花的分布中心，栽培历史超过千年。茶树的叶片则用于制茶，是世界上最受欢迎的饮品之一。",
     "https://upload.wikimedia.org/wikipedia/commons/0/0e/Camellia_japonica_flower.jpg",
     "山茶科 Theaceae", "东亚", "冬季至春季",
     "https://baike.baidu.com/item/山茶花",
     "理想的爱、含蓄之美、谦逊"),

    ("虞美人", "Papaver rhoeas", "Poppy",
     "虞美人是罂粟科罂粟属的一年生草本植物。花朵有4-6片花瓣，多为鲜红色，也有白、粉、橙、黄等颜色。红罂粟是纪念阵亡将士的象征，灵感来源于一战诗歌《在弗兰德斯战场》。罂粟籽则广泛应用于烘焙和烹饪。虞美人在中国文化中象征离别与思念。",
     "https://upload.wikimedia.org/wikipedia/commons/4/4b/Poppy_flower_%28Papaver_rhoeas%29.jpg",
     "罂粟科 Papaveraceae", "欧亚、北非", "春末至夏季",
     "https://baike.baidu.com/item/虞美人",
     "离别、思念、安慰"),

    ("紫藤", "Wisteria sinensis", "Wisteria",
     "紫藤是豆科紫藤属的落叶攀援藤本植物。其最引人注目的特征是春季垂挂而下的瀑布般的紫色花序，芬芳迷人。一棵成熟的紫藤可活百年，每年春天能开数千个花序。世界上最著名的紫藤在日本足利花卉公园，树龄超过150年。",
     "https://upload.wikimedia.org/wikipedia/commons/4/45/Wisteria_sinensis_flowering.jpg",
     "豆科 Fabaceae", "东亚、北美", "春季",
     "https://baike.baidu.com/item/紫藤",
     "执着的爱、浪漫、思念"),

    ("大丽花", "Dahlia pinnata", "Dahlia",
     "大丽花是菊科大丽花属的多年生块根植物，原产于墨西哥和中美洲。全球有42个物种和超过五万七千个注册品种。花色几乎涵盖除纯蓝外的所有颜色，花径从小至5厘米到大至30厘米的'餐盘大小'均有。大丽花是墨西哥的国花。",
     "https://upload.wikimedia.org/wikipedia/commons/5/5a/Dahlia_pinnata_flower.jpg",
     "菊科 Asteraceae", "墨西哥、中美洲", "夏季至秋季",
     "https://baike.baidu.com/item/大丽花",
     "大吉大利、优雅、富贵"),

    ("栀子花", "Gardenia jasminoides", "Gardenia",
     "栀子花是茜草科栀子属的常绿灌木，原产于热带亚洲和非洲。花朵洁白如雪、芬芳馥郁，叶片浓绿光亮。栀子花广泛用于香水、花茶和园艺观赏，是婚礼花束和胸花的常见选择。在中国文学中，栀子花常被用来象征纯洁的爱情和青春的美好。",
     "https://upload.wikimedia.org/wikipedia/commons/1/14/Gardenia_Flower.jpg",
     "茜草科 Rubiaceae", "热带亚洲、非洲", "春末至夏季",
     "https://baike.baidu.com/item/栀子花",
     "永恒的爱、喜悦、纯洁"),

    ("绣球花", "Hydrangea macrophylla", "Hydrangea",
     "绣球花是绣球科绣球属的观赏灌木，以其硕大的球形花序著称。有趣的是，绣球花的花色会随土壤酸碱度而变化：酸性土开蓝色花，碱性土开粉色花，因此被称为'天然的土壤酸碱指示剂'。绣球花在日本和欧洲的庭院中极为常见。",
     "https://upload.wikimedia.org/wikipedia/commons/3/3a/Hydrangea_macrophylla_-_Bigleaf_hydrangea.jpg",
     "绣球科 Hydrangeaceae", "亚洲、美洲", "夏季",
     "https://baike.baidu.com/item/绣球花",
     "希望、美满、团聚"),

    ("万寿菊", "Tagetes erecta", "Marigold",
     "万寿菊是菊科万寿菊属的一年生草本植物，花色从金黄到深橙红。万寿菊在印度和墨西哥的文化庆典中扮演重要角色，特别是墨西哥亡灵节的装饰。在蔬菜园中，万寿菊也作为伴生植物，其根系能释放天然物质驱避部分害虫。",
     "https://upload.wikimedia.org/wikipedia/commons/d/dd/Tagetes_erecta_flower.jpg",
     "菊科 Asteraceae", "墨西哥、中美洲", "夏季至秋季",
     "https://baike.baidu.com/item/万寿菊",
     "健康长寿、友谊、欢乐"),

    ("三角梅", "Bougainvillea spectabilis", "Bougainvillea",
     "三角梅是紫茉莉科叶子花属的攀援灌木。真正的花朵是小而白的，但每三朵花被三片或六片色彩鲜艳的苞片包围，呈现粉、紫、红、橙、白、黄等斑斓色彩。原产南美，现已遍布全球温暖地区，是中国南方城市最常见的绿化花卉之一。",
     "https://upload.wikimedia.org/wikipedia/commons/7/7e/Bougainvillea_spectabilis.jpg",
     "紫茉莉科 Nyctaginaceae", "南美洲", "全年（热带）",
     "https://baike.baidu.com/item/三角梅",
     "热情、坚韧、永不放弃"),

    ("丁香花", "Syringa vulgaris", "Lilac",
     "丁香花是木犀科丁香属的落叶灌木或小乔木，春季开花，花序芳香扑鼻。花色以紫色和白色为主，其甜美馥郁的香气是春天最令人难忘的气息之一。丁香花自16世纪开始被园艺栽培，在中国古典诗词中常被用来吟咏离愁别绪和爱情的青涩。",
     "https://upload.wikimedia.org/wikipedia/commons/6/6b/Syringa_vulgaris_flowers.jpg",
     "木犀科 Oleaceae", "东南欧", "春季",
     "https://baike.baidu.com/item/丁香花",
     "初恋、青春回忆、纯洁"),

    ("杜鹃花", "Rhododendron simsii", "Azalea",
     "杜鹃花是杜鹃花科杜鹃花属的常绿或落叶灌木，春季盛花时满枝花朵，极为壮观。杜鹃花分布于亚洲、欧洲和北美，中国西南地区是其分布中心。在中国文化中，杜鹃花象征爱情和思乡之情，相传杜鹃花是由杜鹃鸟啼血染红的。",
     "https://upload.wikimedia.org/wikipedia/commons/1/19/Azalea_flower.jpg",
     "杜鹃花科 Ericaceae", "亚洲、欧洲、北美", "春季",
     "https://baike.baidu.com/item/杜鹃花",
     "爱的喜悦、节制、思乡"),

    ("康乃馨", "Dianthus caryophyllus", "Carnation",
     "康乃馨是石竹科石竹属的多年生草本植物。其花瓣边缘呈锯齿状，散发出独特的辛香。不同颜色有不同寓意——红色代表母爱，粉色代表感恩，白色代表纯洁。康乃馨是母亲节的传统花卉，也是西班牙、摩纳哥等国的国花。",
     "https://upload.wikimedia.org/wikipedia/commons/6/64/Carnation_flower.jpg",
     "石竹科 Caryophyllaceae", "地中海地区", "春末至夏季",
     "https://baike.baidu.com/item/康乃馨",
     "母爱、感恩、温馨祝福"),

    ("勿忘我", "Myosotis sylvatica", "Forget-me-not",
     "勿忘我是一种精致小巧的花卉，开着迷人的蓝色小花，花心是淡黄色。其名字和关于真爱与怀念的象征意义源自一个中世纪的德国传说。这些低矮多年生植物容易自播繁衍，在春季花园和林缘形成蓝色花海。勿忘我是美国阿拉斯加州的州花。",
     "https://upload.wikimedia.org/wikipedia/commons/f/f5/Myosotis_sylvatica_flowers.jpg",
     "紫草科 Boraginaceae", "欧洲、亚洲", "春季",
     "https://baike.baidu.com/item/勿忘我",
     "永恒的记忆、真爱、勿忘我"),
]


def download_and_store_image(image_url, flower_name):
    """Download an image from URL and save locally. Returns local path or original URL."""
    if not image_url or image_url.startswith("/uploads/"):
        return image_url

    os.makedirs(ENCYCLOPEDIA_DIR, exist_ok=True)

    safe_name = "".join(c for c in flower_name if c.isalnum() or c in "_- ")[:20]
    ext = ".jpg"
    if ".png" in image_url:
        ext = ".png"
    elif ".webp" in image_url:
        ext = ".webp"

    local_name = f"{safe_name}{ext}"
    local_path = os.path.join(ENCYCLOPEDIA_DIR, local_name)
    local_url = f"/uploads/encyclopedia/{local_name}"

    if os.path.exists(local_path) and os.path.getsize(local_path) > 1000:
        return local_url

    try:
        resp = requests.get(image_url, headers=IMG_HEADERS, timeout=15)
        if resp.status_code == 200 and len(resp.content) > 1000:
            with open(local_path, "wb") as f:
                f.write(resp.content)
            return local_url
    except Exception:
        pass

    return image_url


def seed():
    count = flower_count()
    if count >= len(FLOWERS):
        return count

    for f in FLOWERS:
        if len(f) == 9:
            name, sci, name_en, desc, img, family, origin, season, wiki = f
            flang = ""
        else:
            name, sci, name_en, desc, img, family, origin, season, wiki, flang = f
        insert_flower(name, sci, desc, img, family, origin, season, wiki, name_en, flang)

    # Skip image download on Render (use RENDER env var)
    if os.environ.get("RENDER"):
        print(f"Seeded {len(FLOWERS)} flowers (skipping image download on Render).")
    else:
        print(f"Seeded {len(FLOWERS)} flowers. Downloading images...")
        _download_images()

    return flower_count()


def _download_images():
    """Download all flower images that aren't already local."""
    flowers = get_all_flowers(limit=200)
    for flower in flowers:
        img_url = flower["image_url"]
        if not img_url or img_url.startswith("/uploads/"):
            continue
        local_url = download_and_store_image(img_url, flower["name"])
        if local_url != img_url:
            update_flower(
                flower["id"], flower["name"], flower["scientific_name"],
                flower["description"], local_url, flower["family"],
                flower["origin"], flower["blooming_season"],
                flower["wikipedia_url"], flower["name_en"],
                flower.get("flower_language", ""),
            )
            print(f"  Downloaded: {flower['name']} → {local_url}")
