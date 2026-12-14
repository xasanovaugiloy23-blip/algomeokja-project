import 'package:flutter/material.dart';
import '../services/api_service.dart';

class FridgeScreen extends StatefulWidget {
  const FridgeScreen({super.key});

  @override
  State<FridgeScreen> createState() => _FridgeScreenState();
}

class _FridgeScreenState extends State<FridgeScreen> {
  List<Map<String, dynamic>> _ingredients = [];

  bool _loading = true;

  String _selectedCategory = '전체';

  @override
  void initState() {
    super.initState();
    _loadIngredients();
  }

  // ============================================================
  // DB에서 재료 가져오기
  // ============================================================

  Future<void> _loadIngredients() async {
    try {
      final result = await ApiService.getIngredients();

      if (!mounted) return;

      setState(() {
        _ingredients = result;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _loading = false;
      });

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('재료를 불러오지 못했습니다: $e')));
    }
  }

  // ============================================================
  // 같은 재료 전체 삭제
  // ============================================================

  Future<void> _deleteIngredient(List<int> ids) async {
    try {
      for (final id in ids) {
        await ApiService.deleteIngredient(id);
      }

      await _loadIngredients();

      if (!mounted) return;

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('재료가 모두 삭제되었습니다.')));
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('삭제 실패: $e')));
    }
  }

  // ============================================================
  // 상태별 색상
  // ============================================================

  Color _mainColor(String status) {
    switch (status) {
      case 'urgent':
        return const Color(0xffEF6B61);

      case 'expired':
        return const Color(0xffE53935);

      case 'warning':
        return const Color(0xffF2A93B);

      case 'fresh':
        return const Color(0xff4CAF6A);

      default:
        return const Color(0xff7A8793);
    }
  }

  Color _backgroundColor(String status) {
    switch (status) {
      case 'urgent':
        return const Color(0xfffff1ef);

      case 'expired':
        return const Color(0xffffeeee);

      case 'warning':
        return const Color(0xfffff8ea);

      case 'fresh':
        return const Color(0xfff1faf3);

      default:
        return const Color(0xfff5f7f6);
    }
  }

  Color _borderColor(String status) {
    switch (status) {
      case 'urgent':
      case 'expired':
        return const Color(0xffffb3ad);

      case 'warning':
        return const Color(0xffffd38a);

      case 'fresh':
        return const Color(0xffb6e3c1);

      default:
        return const Color(0xffdfe5e1);
    }
  }

  String _statusText(String status) {
    switch (status) {
      case 'urgent':
        return '임박';

      case 'expired':
        return '만료';

      case 'warning':
        return '주의';

      case 'fresh':
        return '신선';

      default:
        return '확인 필요';
    }
  }

  // ============================================================
  // 이모지
  // ============================================================

  String _emoji(String name) {
    final n = name.trim().toLowerCase();

    // ==========================================================
    // 🥚 계란
    // ==========================================================
    if (n.contains('계란') ||
        n.contains('달걀') ||
        n.contains('메추리알') ||
        n.contains('오리알')) {
      return '🥚';
    }

    // ==========================================================
    // 🥛 유제품
    // ==========================================================
    if (n.contains('우유')) return '🥛';

    if (n.contains('치즈') ||
        n.contains('모짜렐라') ||
        n.contains('모차렐라') ||
        n.contains('체다') ||
        n.contains('리코타') ||
        n.contains('파마산') ||
        n.contains('마스카포네')) {
      return '🧀';
    }

    if (n.contains('요거트') || n.contains('요구르트')) {
      return '🥣';
    }

    if (n.contains('버터')) return '🧈';

    if (n.contains('생크림') || n.contains('연유') || n.contains('크림')) {
      return '🥛';
    }

    // ==========================================================
    // 🥩 육류
    // ==========================================================
    if (n.contains('닭') || n.contains('치킨')) {
      return '🍗';
    }

    if (n.contains('돼지') ||
        n.contains('삼겹살') ||
        n.contains('목살') ||
        n.contains('돼지고기')) {
      return '🥓';
    }

    if (n.contains('소고기') ||
        n.contains('쇠고기') ||
        n.contains('한우') ||
        n.contains('갈비') ||
        n.contains('스테이크') ||
        n.contains('불고기')) {
      return '🥩';
    }

    if (n.contains('오리') || n.contains('오리고기')) {
      return '🍖';
    }

    if (n.contains('양고기')) {
      return '🍖';
    }

    if (n.contains('베이컨')) return '🥓';

    if (n.contains('햄') || n.contains('스팸') || n.contains('소시지')) {
      return '🌭';
    }

    if (n.contains('다짐육')) return '🥩';

    // ==========================================================
    // 🐟 해산물
    // ==========================================================
    if (n.contains('연어')) return '🐟';

    if (n.contains('고등어') ||
        n.contains('참치') ||
        n.contains('꽁치') ||
        n.contains('갈치') ||
        n.contains('대구') ||
        n.contains('광어') ||
        n.contains('우럭') ||
        n.contains('도미') ||
        n.contains('송어') ||
        n.contains('생선')) {
      return '🐟';
    }

    if (n.contains('새우')) return '🦐';

    if (n.contains('게') || n.contains('꽃게') || n.contains('대게')) {
      return '🦀';
    }

    if (n.contains('오징어')) return '🦑';

    if (n.contains('문어') || n.contains('낙지') || n.contains('주꾸미')) {
      return '🐙';
    }

    if (n.contains('굴')) return '🦪';

    if (n.contains('조개') ||
        n.contains('바지락') ||
        n.contains('홍합') ||
        n.contains('소라') ||
        n.contains('전복')) {
      return '🐚';
    }

    if (n.contains('멸치')) return '🐟';

    if (n.contains('어묵') || n.contains('맛살')) {
      return '🍥';
    }

    // ==========================================================
    // 🍎 과일
    // ==========================================================
    if (n.contains('사과')) return '🍎';

    if (n.contains('배')) return '🍐';

    if (n.contains('바나나')) return '🍌';

    if (n.contains('딸기')) return '🍓';

    if (n.contains('포도')) return '🍇';

    if (n.contains('수박')) return '🍉';

    if (n.contains('참외')) return '🍈';

    if (n.contains('멜론')) return '🍈';

    if (n.contains('복숭아')) return '🍑';

    if (n.contains('자두')) return '🫐';

    if (n.contains('귤') || n.contains('오렌지')) {
      return '🍊';
    }

    if (n.contains('레몬')) return '🍋';

    if (n.contains('라임')) return '🍋';

    if (n.contains('자몽')) return '🍊';

    if (n.contains('망고')) return '🥭';

    if (n.contains('파인애플')) return '🍍';

    if (n.contains('키위')) return '🥝';

    if (n.contains('체리')) return '🍒';

    if (n.contains('블루베리')) return '🫐';

    if (n.contains('라즈베리')) return '🫐';

    if (n.contains('석류')) return '🍎';

    if (n.contains('감') || n.contains('곶감')) {
      return '🍊';
    }

    if (n.contains('무화과')) return '🫐';

    if (n.contains('아보카도')) return '🥑';

    if (n.contains('코코넛')) return '🥥';

    // ==========================================================
    // 🍅 채소
    // ==========================================================
    if (n.contains('토마토') || n.contains('방울토마토')) {
      return '🍅';
    }

    if (n.contains('브로콜리')) return '🥦';

    if (n.contains('콜리플라워')) return '🥦';

    if (n.contains('양파')) return '🧅';

    if (n.contains('대파') || n.contains('쪽파') || n.contains('파')) {
      return '🌱';
    }

    if (n.contains('마늘')) return '🧄';

    if (n.contains('생강')) return '🫚';

    if (n.contains('당근')) return '🥕';

    if (n.contains('감자')) return '🥔';

    if (n.contains('고구마')) return '🍠';

    if (n.contains('오이')) return '🥒';

    if (n.contains('가지')) return '🍆';

    if (n.contains('배추')) return '🥬';

    if (n.contains('양배추')) return '🥬';

    if (n.contains('상추')) return '🥬';

    if (n.contains('깻잎')) return '🌿';

    if (n.contains('시금치')) return '🥬';

    if (n.contains('부추')) return '🌿';

    if (n.contains('미나리')) return '🌿';

    if (n.contains('콩나물') || n.contains('숙주')) {
      return '🌱';
    }

    // ⭐ 고추는 청양고추를 먼저 처리
    if (n.contains('청양고추')) return '🌶️';

    if (n.contains('고추')) return '🌶️';

    if (n.contains('파프리카') || n.contains('피망')) {
      return '🫑';
    }

    if (n.contains('애호박') || n.contains('호박')) {
      return '🎃';
    }

    if (n.contains('단호박')) return '🎃';

    if (n.contains('옥수수')) return '🌽';

    if (n.contains('팽이버섯') ||
        n.contains('표고버섯') ||
        n.contains('느타리버섯') ||
        n.contains('새송이버섯') ||
        n.contains('버섯')) {
      return '🍄';
    }

    if (n.contains('아스파라거스')) return '🌱';

    if (n.contains('셀러리')) return '🌿';

    if (n.contains('연근')) return '🪷';

    if (n.contains('우엉')) return '🌿';

    if (n.contains('비트')) return '🫜';

    if (n.contains('케일')) return '🥬';

    // ==========================================================
    // 🌱 콩류 / 두부
    // ==========================================================
    if (n.contains('두부') || n.contains('순두부') || n.contains('연두부')) {
      return '🧊';
    }

    if (n.contains('콩') ||
        n.contains('검은콩') ||
        n.contains('병아리콩') ||
        n.contains('렌틸콩') ||
        n.contains('완두콩')) {
      return '🫘';
    }

    // ==========================================================
    // 🍚 곡류 / 면 / 빵
    // ==========================================================
    if (n.contains('쌀') ||
        n.contains('밥') ||
        n.contains('현미') ||
        n.contains('잡곡')) {
      return '🍚';
    }

    if (n.contains('밀가루') || n.contains('밀')) {
      return '🌾';
    }

    if (n.contains('라면')) return '🍜';

    if (n.contains('국수') || n.contains('소면') || n.contains('우동')) {
      return '🍜';
    }

    if (n.contains('파스타') || n.contains('스파게티') || n.contains('마카로니')) {
      return '🍝';
    }

    if (n.contains('빵') || n.contains('식빵') || n.contains('베이글')) {
      return '🍞';
    }

    if (n.contains('또띠아')) return '🌯';

    if (n.contains('떡')) return '🍡';

    // ==========================================================
    // 🧂 양념 / 조미료
    // ==========================================================
    if (n.contains('소금')) return '🧂';

    if (n.contains('설탕')) return '🍚';

    if (n.contains('간장')) return '🫙';

    if (n.contains('고추장') || n.contains('된장')) {
      return '🫙';
    }

    if (n.contains('식초')) return '🫙';

    if (n.contains('참기름') ||
        n.contains('들기름') ||
        n.contains('식용유') ||
        n.contains('올리브유')) {
      return '🫗';
    }

    if (n.contains('후추')) return '🧂';

    if (n.contains('케첩')) return '🍅';

    if (n.contains('마요네즈')) return '🥫';

    if (n.contains('머스타드')) return '🌭';

    if (n.contains('카레')) return '🍛';

    if (n.contains('고춧가루')) return '🌶️';

    if (n.contains('굴소스') ||
        n.contains('액젓') ||
        n.contains('맛술') ||
        n.contains('소스') ||
        n.contains('양념')) {
      return '🫙';
    }

    if (n.contains('꿀')) return '🍯';

    // ==========================================================
    // 🥜 견과류
    // ==========================================================
    if (n.contains('아몬드') ||
        n.contains('호두') ||
        n.contains('땅콩') ||
        n.contains('캐슈넛') ||
        n.contains('피스타치오') ||
        n.contains('잣') ||
        n.contains('견과')) {
      return '🥜';
    }

    if (n.contains('밤')) return '🌰';

    // ==========================================================
    // 🥟 가공식품
    // ==========================================================
    if (n.contains('만두')) return '🥟';

    if (n.contains('피자')) return '🍕';

    if (n.contains('돈까스')) return '🍖';

    if (n.contains('튀김')) return '🍤';

    if (n.contains('떡볶이')) return '🍲';

    if (n.contains('냉동')) return '🧊';

    // ==========================================================
    // ☕ 음료
    // ==========================================================
    if (n.contains('커피')) return '☕';

    if (n.contains('주스') || n.contains('쥬스')) {
      return '🧃';
    }

    if (n.contains('콜라') || n.contains('사이다') || n.contains('탄산')) {
      return '🥤';
    }

    if (n.contains('녹차') || n.contains('홍차') || n.contains('차')) {
      return '🍵';
    }

    if (n.contains('음료')) return '🥤';

    // ==========================================================
    // 🍪 간식
    // ==========================================================
    if (n.contains('과자')) return '🍪';

    if (n.contains('쿠키')) return '🍪';

    if (n.contains('초콜릿')) return '🍫';

    if (n.contains('사탕')) return '🍬';

    if (n.contains('젤리')) return '🍬';

    if (n.contains('아이스크림')) return '🍦';

    if (n.contains('케이크')) return '🍰';

    // ==========================================================
    // ❓ 기타
    // ==========================================================
    return '🥬';
  }

  // ============================================================
  // 카테고리
  // ============================================================

  String _category(String name) {
    final n = name.trim().toLowerCase();

    // ==========================================================
    // 🥚 계란
    // ==========================================================
    if (n.contains('계란') ||
        n.contains('달걀') ||
        n.contains('메추리알') ||
        n.contains('오리알')) {
      return '계란';
    }

    // ==========================================================
    // 🥛 유제품
    // ==========================================================
    if (n.contains('우유') ||
        n.contains('치즈') ||
        n.contains('요거트') ||
        n.contains('요구르트') ||
        n.contains('버터') ||
        n.contains('생크림') ||
        n.contains('크림') ||
        n.contains('연유') ||
        n.contains('사워크림') ||
        n.contains('모짜렐라') ||
        n.contains('모차렐라') ||
        n.contains('체다') ||
        n.contains('리코타') ||
        n.contains('파마산') ||
        n.contains('마스카포네')) {
      return '유제품';
    }

    // ==========================================================
    // 🥩 육류
    // ==========================================================
    if (n.contains('소고기') ||
        n.contains('쇠고기') ||
        n.contains('한우') ||
        n.contains('돼지고기') ||
        n.contains('돼지') ||
        n.contains('삼겹살') ||
        n.contains('목살') ||
        n.contains('앞다리살') ||
        n.contains('뒷다리살') ||
        n.contains('닭고기') ||
        n.contains('닭') ||
        n.contains('오리고기') ||
        n.contains('오리') ||
        n.contains('양고기') ||
        n.contains('양고기') ||
        n.contains('갈비') ||
        n.contains('스테이크') ||
        n.contains('불고기') ||
        n.contains('다짐육') ||
        n.contains('소시지') ||
        n.contains('햄') ||
        n.contains('베이컨') ||
        n.contains('스팸')) {
      return '육류';
    }

    // ==========================================================
    // 🐟 해산물
    // ==========================================================
    if (n.contains('연어') ||
        n.contains('고등어') ||
        n.contains('참치') ||
        n.contains('오징어') ||
        n.contains('문어') ||
        n.contains('낙지') ||
        n.contains('주꾸미') ||
        n.contains('새우') ||
        n.contains('게') ||
        n.contains('꽃게') ||
        n.contains('대게') ||
        n.contains('조개') ||
        n.contains('바지락') ||
        n.contains('홍합') ||
        n.contains('굴') ||
        n.contains('전복') ||
        n.contains('소라') ||
        n.contains('멸치') ||
        n.contains('꽁치') ||
        n.contains('갈치') ||
        n.contains('대구') ||
        n.contains('광어') ||
        n.contains('우럭') ||
        n.contains('도미') ||
        n.contains('송어') ||
        n.contains('생선') ||
        n.contains('어묵') ||
        n.contains('맛살')) {
      return '해산물';
    }

    // ==========================================================
    // 🍎 과일
    // ==========================================================
    if (n.contains('사과') ||
        n.contains('배') ||
        n.contains('바나나') ||
        n.contains('딸기') ||
        n.contains('포도') ||
        n.contains('수박') ||
        n.contains('참외') ||
        n.contains('멜론') ||
        n.contains('복숭아') ||
        n.contains('자두') ||
        n.contains('살구') ||
        n.contains('귤') ||
        n.contains('오렌지') ||
        n.contains('레몬') ||
        n.contains('라임') ||
        n.contains('자몽') ||
        n.contains('망고') ||
        n.contains('파인애플') ||
        n.contains('키위') ||
        n.contains('석류') ||
        n.contains('블루베리') ||
        n.contains('라즈베리') ||
        n.contains('체리') ||
        n.contains('감') ||
        n.contains('곶감') ||
        n.contains('무화과') ||
        n.contains('아보카도') ||
        n.contains('코코넛')) {
      return '과일';
    }

    // ==========================================================
    // 🥬 채소
    // ==========================================================
    if (n.contains('토마토') ||
        n.contains('방울토마토') ||
        n.contains('브로콜리') ||
        n.contains('콜리플라워') ||
        n.contains('양파') ||
        n.contains('대파') ||
        n.contains('쪽파') ||
        n.contains('파') ||
        n.contains('당근') ||
        n.contains('감자') ||
        n.contains('고구마') ||
        n.contains('무') ||
        n.contains('배추') ||
        n.contains('양배추') ||
        n.contains('상추') ||
        n.contains('깻잎') ||
        n.contains('시금치') ||
        n.contains('부추') ||
        n.contains('미나리') ||
        n.contains('콩나물') ||
        n.contains('숙주') ||
        n.contains('오이') ||
        n.contains('가지') ||
        n.contains('애호박') ||
        n.contains('호박') ||
        n.contains('단호박') ||
        n.contains('파프리카') ||
        n.contains('피망') ||
        n.contains('고추') ||
        n.contains('청양고추') ||
        n.contains('마늘') ||
        n.contains('생강') ||
        n.contains('옥수수') ||
        n.contains('버섯') ||
        n.contains('팽이버섯') ||
        n.contains('표고버섯') ||
        n.contains('느타리버섯') ||
        n.contains('새송이버섯') ||
        n.contains('아스파라거스') ||
        n.contains('셀러리') ||
        n.contains('연근') ||
        n.contains('우엉') ||
        n.contains('비트') ||
        n.contains('케일') ||
        n.contains('샐러드') ||
        n.contains('채소') ||
        n.contains('야채')) {
      return '채소';
    }

    // ==========================================================
    // 🌱 두부 / 콩류
    // ==========================================================
    if (n.contains('두부') ||
        n.contains('순두부') ||
        n.contains('연두부') ||
        n.contains('콩') ||
        n.contains('검은콩') ||
        n.contains('병아리콩') ||
        n.contains('렌틸콩') ||
        n.contains('완두콩')) {
      return '콩류';
    }

    // ==========================================================
    // 🍚 곡류 / 면 / 빵
    // ==========================================================
    if (n.contains('쌀') ||
        n.contains('밥') ||
        n.contains('현미') ||
        n.contains('잡곡') ||
        n.contains('밀') ||
        n.contains('밀가루') ||
        n.contains('국수') ||
        n.contains('소면') ||
        n.contains('우동') ||
        n.contains('라면') ||
        n.contains('파스타') ||
        n.contains('스파게티') ||
        n.contains('마카로니') ||
        n.contains('빵') ||
        n.contains('식빵') ||
        n.contains('베이글') ||
        n.contains('또띠아') ||
        n.contains('떡')) {
      return '곡류/면류';
    }

    // ==========================================================
    // 🧂 양념 / 조미료
    // ==========================================================
    if (n.contains('소금') ||
        n.contains('설탕') ||
        n.contains('간장') ||
        n.contains('고추장') ||
        n.contains('된장') ||
        n.contains('식초') ||
        n.contains('참기름') ||
        n.contains('들기름') ||
        n.contains('식용유') ||
        n.contains('올리브유') ||
        n.contains('후추') ||
        n.contains('케첩') ||
        n.contains('마요네즈') ||
        n.contains('머스타드') ||
        n.contains('카레') ||
        n.contains('고춧가루') ||
        n.contains('다진마늘') ||
        n.contains('굴소스') ||
        n.contains('액젓') ||
        n.contains('맛술') ||
        n.contains('올리고당') ||
        n.contains('물엿') ||
        n.contains('꿀') ||
        n.contains('드레싱') ||
        n.contains('소스') ||
        n.contains('양념')) {
      return '양념/조미료';
    }

    // ==========================================================
    // 🥜 견과류
    // ==========================================================
    if (n.contains('아몬드') ||
        n.contains('호두') ||
        n.contains('땅콩') ||
        n.contains('캐슈넛') ||
        n.contains('피스타치오') ||
        n.contains('잣') ||
        n.contains('견과') ||
        n.contains('밤')) {
      return '견과류';
    }

    // ==========================================================
    // 🧊 냉동식품 / 가공식품
    // ==========================================================
    if (n.contains('만두') ||
        n.contains('냉동') ||
        n.contains('피자') ||
        n.contains('튀김') ||
        n.contains('돈까스') ||
        n.contains('떡볶이')) {
      return '가공식품';
    }

    // ==========================================================
    // 🥤 음료
    // ==========================================================
    if (n.contains('주스') ||
        n.contains('쥬스') ||
        n.contains('콜라') ||
        n.contains('사이다') ||
        n.contains('탄산') ||
        n.contains('커피') ||
        n.contains('차') ||
        n.contains('녹차') ||
        n.contains('홍차') ||
        n.contains('음료')) {
      return '음료';
    }

    // ==========================================================
    // 🍪 간식
    // ==========================================================
    if (n.contains('과자') ||
        n.contains('쿠키') ||
        n.contains('초콜릿') ||
        n.contains('사탕') ||
        n.contains('젤리') ||
        n.contains('아이스크림') ||
        n.contains('케이크')) {
      return '간식';
    }

    // ==========================================================
    // 기타
    // ==========================================================
    return '기타';
  }

  // ============================================================
  // 필터링
  // ============================================================

  List<Map<String, dynamic>> get _filteredIngredients {
    if (_selectedCategory == '전체') {
      return _ingredients;
    }

    return _ingredients.where((item) {
      final name = item['name']?.toString() ?? '';

      return _category(name) == _selectedCategory;
    }).toList();
  }

  // ============================================================
  // 재료 카드
  // ============================================================

  Widget _ingredientCard(Map<String, dynamic> item) {
    final List<int> ids = List<int>.from(item['ids'] ?? []);

    final String name = item['name']?.toString() ?? '';

    final String expiration = item['expiration_date']?.toString() ?? '';

    final String status = item['status']?.toString() ?? 'unknown';

    final int quantity = item['quantity'] as int? ?? 1;

    final int? days = item['days_left'];

    final color = _mainColor(status);
    final background = _backgroundColor(status);
    final border = _borderColor(status);

    return Container(
      padding: const EdgeInsets.all(16),

      decoration: BoxDecoration(
        color: background,

        borderRadius: BorderRadius.circular(22),

        border: Border.all(color: border, width: 1.2),
      ),

      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,

        children: [
          // ------------------------------------------------------
          // 상태 + 삭제
          // ------------------------------------------------------
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,

            children: [
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 11,
                  vertical: 5,
                ),

                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.75),

                  borderRadius: BorderRadius.circular(20),

                  border: Border.all(color: color, width: 1),
                ),

                child: Text(
                  _statusText(status),

                  style: TextStyle(
                    color: color,
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),

              GestureDetector(
                onTap: () {
                  _deleteIngredient(ids);
                },

                child: Container(
                  width: 30,
                  height: 30,

                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.7),

                    shape: BoxShape.circle,
                  ),

                  child: const Icon(
                    Icons.close,
                    size: 18,
                    color: Color(0xff6E7C86),
                  ),
                ),
              ),
            ],
          ),

          const SizedBox(height: 10),

          // ------------------------------------------------------
          // 이모지 + 이름
          // ------------------------------------------------------
          Center(
            child: Text(_emoji(name), style: const TextStyle(fontSize: 42)),
          ),

          const SizedBox(height: 7),

          Center(
            child: Text(
              name,

              maxLines: 1,
              overflow: TextOverflow.ellipsis,

              style: const TextStyle(
                fontSize: 19,
                fontWeight: FontWeight.w700,
                color: Color(0xff18212F),
              ),
            ),
          ),

          const SizedBox(height: 5),

          Center(
            child: Text(
              '$quantity개 · ${_category(name)}',

              style: TextStyle(color: Colors.grey.shade600, fontSize: 13),
            ),
          ),

          const Spacer(),

          // ------------------------------------------------------
          // 유통기한
          // ------------------------------------------------------
          Container(
            width: double.infinity,

            padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 8),

            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.65),

              borderRadius: BorderRadius.circular(12),
            ),

            child: Row(
              children: [
                Icon(
                  Icons.calendar_today_outlined,
                  size: 14,
                  color: Colors.grey.shade600,
                ),

                const SizedBox(width: 5),

                Expanded(
                  child: Text(
                    expiration.isEmpty ? '유통기한 없음' : expiration,

                    style: TextStyle(fontSize: 12, color: Colors.grey.shade600),
                  ),
                ),

                if (days != null)
                  Text(
                    days < 0 ? '만료' : 'D-$days',

                    style: TextStyle(
                      color: color,
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // ============================================================
  // 카테고리 버튼
  // ============================================================

  Widget _categoryChip(String text) {
    final bool selected = _selectedCategory == text;

    return GestureDetector(
      onTap: () {
        setState(() {
          _selectedCategory = text;
        });
      },

      child: Container(
        margin: const EdgeInsets.only(right: 8),

        padding: const EdgeInsets.symmetric(horizontal: 17, vertical: 10),

        decoration: BoxDecoration(
          color: selected ? const Color(0xff18212F) : const Color(0xffEEF1F2),

          borderRadius: BorderRadius.circular(25),
        ),

        child: Text(
          text,

          style: TextStyle(
            color: selected ? Colors.white : const Color(0xff3E474F),

            fontSize: 13,

            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    );
  }

  // ============================================================
  // 화면
  // ============================================================

  @override
  Widget build(BuildContext context) {
    final filteredIngredients = _filteredIngredients;

    final urgentCount = _ingredients.where((item) {
      final status = item['status']?.toString();

      return status == 'urgent' || status == 'expired';
    }).length;

    return Scaffold(
      backgroundColor: const Color(0xffFAFBFA),

      appBar: AppBar(
        backgroundColor: const Color(0xffFAFBFA),

        elevation: 0,

        titleSpacing: 20,

        title: const Text(
          'MY 냉장고',

          style: TextStyle(
            fontSize: 22,
            fontWeight: FontWeight.w800,
            color: Color(0xff18212F),
          ),
        ),

        actions: [
          IconButton(
            onPressed: _loadIngredients,

            icon: const Icon(Icons.refresh_rounded, color: Color(0xff53616B)),
          ),

          const SizedBox(width: 8),
        ],
      ),

      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadIngredients,

              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 4, 20, 30),

                children: [
                  // ------------------------------------------------
                  // 냉장고 소개
                  // ------------------------------------------------
                  Text(
                    '${_ingredients.length}개의 식재료를 관리하고 있어요 🌱',

                    style: TextStyle(fontSize: 15, color: Colors.grey.shade600),
                  ),

                  const SizedBox(height: 18),

                  // ------------------------------------------------
                  // 임박 알림
                  // ------------------------------------------------
                  if (urgentCount > 0)
                    Container(
                      padding: const EdgeInsets.all(17),

                      decoration: BoxDecoration(
                        gradient: const LinearGradient(
                          colors: [Color(0xfffff1ef), Color(0xfffff8f6)],
                        ),

                        borderRadius: BorderRadius.circular(20),

                        border: Border.all(color: const Color(0xffffc1ba)),
                      ),

                      child: Row(
                        children: [
                          Container(
                            width: 42,
                            height: 42,

                            decoration: BoxDecoration(
                              color: const Color(0xffffdfdb),

                              borderRadius: BorderRadius.circular(14),
                            ),

                            child: const Icon(
                              Icons.priority_high_rounded,
                              color: Color(0xffEF6B61),
                            ),
                          ),

                          const SizedBox(width: 12),

                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [
                                const Text(
                                  '먼저 사용해 주세요!',

                                  style: TextStyle(
                                    color: Color(0xffD94D43),
                                    fontSize: 15,
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),

                                const SizedBox(height: 4),

                                Text(
                                  '$urgentCount개의 재료가 유통기한에 가까워요.',
                                  style: TextStyle(
                                    color: Colors.grey.shade700,
                                    fontSize: 12,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),

                  const SizedBox(height: 22),

                  // ------------------------------------------------
                  // 카테고리
                  // ------------------------------------------------
                  SizedBox(
                    height: 42,

                    child: ListView(
                      scrollDirection: Axis.horizontal,

                      children: [
                        _categoryChip('전체'),
                        _categoryChip('채소'),
                        _categoryChip('과일'),
                        _categoryChip('육류'),
                        _categoryChip('해산물'),
                        _categoryChip('유제품'),
                        _categoryChip('계란'),
                        _categoryChip('기타'),
                      ],
                    ),
                  ),

                  const SizedBox(height: 20),

                  // ------------------------------------------------
                  // 재료 없음
                  // ------------------------------------------------
                  if (filteredIngredients.isEmpty)
                    Container(
                      padding: const EdgeInsets.symmetric(vertical: 70),

                      child: Column(
                        children: [
                          const Text('🥬', style: TextStyle(fontSize: 55)),

                          const SizedBox(height: 15),

                          const Text(
                            '아직 재료가 없어요',

                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.bold,
                            ),
                          ),

                          const SizedBox(height: 7),

                          Text(
                            '사진을 업로드해서\n냉장고를 채워보세요.',
                            textAlign: TextAlign.center,

                            style: TextStyle(
                              color: Colors.grey.shade600,
                              height: 1.5,
                            ),
                          ),
                        ],
                      ),
                    )
                  // ------------------------------------------------
                  // 재료 Grid
                  // ------------------------------------------------
                  else
                    GridView.builder(
                      shrinkWrap: true,

                      physics: const NeverScrollableScrollPhysics(),

                      gridDelegate:
                          const SliverGridDelegateWithFixedCrossAxisCount(
                            crossAxisCount: 2,

                            crossAxisSpacing: 12,

                            mainAxisSpacing: 12,

                            childAspectRatio: 0.78,
                          ),

                      itemCount: filteredIngredients.length,

                      itemBuilder: (context, index) {
                        return _ingredientCard(filteredIngredients[index]);
                      },
                    ),
                ],
              ),
            ),
    );
  }
}
