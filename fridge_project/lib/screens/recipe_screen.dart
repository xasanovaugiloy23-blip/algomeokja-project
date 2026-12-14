import 'package:flutter/material.dart';
import 'recipe_detail_screen.dart';
//import 'package:url_launcher/url_launcher.dart';

import '../services/api_service.dart';

class RecipeScreen extends StatefulWidget {
  const RecipeScreen({super.key});

  @override
  State<RecipeScreen> createState() => _RecipeScreenState();
}

class _RecipeScreenState extends State<RecipeScreen> {
  bool _isLoading = true;

  String? _errorMessage;

  List<Map<String, dynamic>> _recipes = [];

  List<String> _fridgeIngredients = [];

  String _selectedCuisine = 'all';

  @override
  void initState() {
    super.initState();
    _loadRecipes();
  }

  // ======================
  // 냉장고 재료 → 추천 레시피
  // ======================

  Future<void> _loadRecipes() async {
    try {
      setState(() {
        _isLoading = true;
        _errorMessage = null;
      });

      // 1. 실제 냉장고 재료 가져오기
      final fridgeData = await ApiService.getIngredients();

      final ingredients = fridgeData
          .map((item) => item['name']?.toString() ?? '')
          .where((name) => name.isNotEmpty)
          .toList();

      _fridgeIngredients = ingredients;

      // 2. 냉장고에 재료가 없는 경우
      if (ingredients.isEmpty) {
        setState(() {
          _recipes = [];
          _isLoading = false;
        });

        return;
      }

      // 3. 백엔드에 재료를 보내서 추천 레시피 받기
      final recipes = await ApiService.getRecommendedRecipes(
        ingredients,
        cuisine: _selectedCuisine,
      );

      if (!mounted) return;

      setState(() {
        _recipes = recipes;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _isLoading = false;
        _errorMessage = e.toString();
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xffF8FAF7),

      appBar: AppBar(
        backgroundColor: const Color(0xffF8FAF7),
        elevation: 0,

        title: const Text(
          '추천 레시피',
          style: TextStyle(fontWeight: FontWeight.bold, color: Colors.black),
        ),

        actions: [
          IconButton(
            onPressed: _loadRecipes,
            icon: const Icon(Icons.refresh, color: Colors.black),
          ),
        ],
      ),

      body: _buildBody(),
    );
  }

  // ======================
  // 화면 내용
  // ======================

  Widget _buildBody() {
    // 로딩
    if (_isLoading) {
      return const Center(
        child: CircularProgressIndicator(color: Color(0xff5DAE45)),
      );
    }

    // 에러
    if (_errorMessage != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(30),

          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,

            children: [
              const Icon(
                Icons.error_outline,
                size: 60,
                color: Colors.redAccent,
              ),

              const SizedBox(height: 15),

              const Text(
                '레시피를 불러오지 못했어요.',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
              ),

              const SizedBox(height: 8),

              Text(
                _errorMessage!,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.grey),
              ),

              const SizedBox(height: 20),

              ElevatedButton(
                onPressed: _loadRecipes,
                child: const Text('다시 시도'),
              ),
            ],
          ),
        ),
      );
    }

    // 냉장고에 재료가 없는 경우
    if (_fridgeIngredients.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(30),

          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,

            children: [
              const Icon(
                Icons.kitchen_outlined,
                size: 70,
                color: Color(0xff5DAE45),
              ),

              const SizedBox(height: 20),

              const Text(
                '냉장고에 재료가 없어요.',
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
              ),

              const SizedBox(height: 10),

              const Text(
                '먼저 냉장고에 재료를 추가해주세요.',
                style: TextStyle(color: Colors.grey),
              ),
            ],
          ),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadRecipes,

      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 10, 20, 30),

        children: [
          _buildHeader(),

          const SizedBox(height: 20),

          _buildFridgeIngredients(),

          const SizedBox(height: 25),

          _buildCuisineSelector(),

          const SizedBox(height: 25),

          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,

            children: [
              const Text(
                '추천 레시피',
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
              ),

              Text(
                '${_recipes.length}개',
                style: const TextStyle(
                  color: Color(0xff5DAE45),
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),

          const SizedBox(height: 15),

          if (_recipes.isEmpty)
            _buildNoRecipe()
          else
            ..._recipes.map((recipe) => _recipeCard(recipe)),
        ],
      ),
    );
  }

  // ======================
  // 상단 안내
  // ======================

  Widget _buildHeader() {
    return Container(
      padding: const EdgeInsets.all(22),

      decoration: BoxDecoration(
        color: const Color(0xffE8F5E3),
        borderRadius: BorderRadius.circular(24),
      ),

      child: const Column(
        crossAxisAlignment: CrossAxisAlignment.start,

        children: [
          Text(
            '내 냉장고를 분석했어요 🤖',
            style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
          ),

          SizedBox(height: 8),

          Text(
            '가지고 있는 재료를 최대한 활용할 수 있는\n레시피를 찾아봤어요.',
            style: TextStyle(color: Colors.grey, height: 1.5),
          ),
        ],
      ),
    );
  }

  // ======================
  // 냉장고 재료
  // ======================

  Widget _buildFridgeIngredients() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,

      children: [
        const Text(
          '현재 냉장고 재료',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
        ),

        const SizedBox(height: 10),

        Wrap(
          spacing: 8,
          runSpacing: 8,

          children: _fridgeIngredients.map((ingredient) {
            return Container(
              padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 8),

              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: const Color(0xffDCE8D8)),
              ),

              child: Text(
                ingredient,
                style: const TextStyle(fontWeight: FontWeight.w500),
              ),
            );
          }).toList(),
        ),
      ],
    );
  }

  // ======================
  // 레시피 카드
  // ======================

  Widget _recipeCard(Map<String, dynamic> recipe) {
    final name = recipe['name']?.toString() ?? '이름 없는 레시피';

    final ingredients =
        (recipe['ingredients'] as List?)?.map((e) => e.toString()).toList() ??
        [];

    final matched =
        (recipe['matched_ingredients'] as List?)
            ?.map((e) => e.toString())
            .toList() ??
        [];

    final missing =
        (recipe['missing_ingredients'] as List?)
            ?.map((e) => e.toString())
            .toList() ??
        [];

    final ratio = (recipe['match_ratio'] as num?)?.toDouble() ?? 0;

    final image = recipe['image']?.toString() ?? '';

    return Container(
      margin: const EdgeInsets.only(bottom: 18),

      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(22),

        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 15,
            offset: const Offset(0, 5),
          ),
        ],
      ),

      child: Padding(
        padding: const EdgeInsets.all(14),

        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,

          children: [
            // =========================================
            // 사진 + 레시피 정보
            // =========================================
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,

              children: [
                _buildRecipeImage(image),

                const SizedBox(width: 14),

                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,

                    children: [
                      Text(
                        name,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,

                        style: const TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),

                      const SizedBox(height: 8),

                      Text(
                        '재료 ${ingredients.length}개',

                        style: const TextStyle(
                          color: Colors.grey,
                          fontSize: 14,
                        ),
                      ),

                      const SizedBox(height: 9),

                      _statusBadge(ratio, missing),
                    ],
                  ),
                ),
              ],
            ),

            const SizedBox(height: 17),

            // =========================================
            // 가지고 있는 재료
            // =========================================
            if (matched.isNotEmpty) ...[
              const Text(
                '✓ 가지고 있는 재료',

                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  color: Color(0xff5DAE45),
                  fontSize: 14,
                ),
              ),

              const SizedBox(height: 7),

              Container(
                width: double.infinity,

                padding: const EdgeInsets.all(11),

                decoration: BoxDecoration(
                  color: const Color(0xffF3FAF0),
                  borderRadius: BorderRadius.circular(12),
                ),

                child: Text(
                  matched.join(' · '),

                  style: const TextStyle(color: Colors.black87, fontSize: 14),
                ),
              ),
            ],

            // =========================================
            // 필요한 재료
            // =========================================
            if (missing.isNotEmpty) ...[
              const SizedBox(height: 12),

              const Text(
                '＋ 필요한 재료',

                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  color: Colors.orange,
                  fontSize: 14,
                ),
              ),

              const SizedBox(height: 7),

              Container(
                width: double.infinity,

                padding: const EdgeInsets.all(11),

                decoration: BoxDecoration(
                  color: const Color(0xfffff7ed),
                  borderRadius: BorderRadius.circular(12),
                ),

                child: Text(
                  missing.join(' · '),

                  style: const TextStyle(color: Colors.black87, fontSize: 14),
                ),
              ),
            ],

            const SizedBox(height: 15),

            // =========================================
            // 상세 페이지 버튼
            // =========================================
            SizedBox(
              width: double.infinity,
              height: 48,

              child: OutlinedButton.icon(
                onPressed: () {
                  Navigator.push(
                    context,

                    MaterialPageRoute(
                      builder: (context) => RecipeDetailScreen(recipe: recipe),
                    ),
                  );
                },

                icon: const Icon(Icons.menu_book_outlined, size: 20),

                label: const Text(
                  '상세 페이지 보기',

                  style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold),
                ),

                style: OutlinedButton.styleFrom(
                  foregroundColor: const Color(0xff5DAE45),

                  side: const BorderSide(color: Color(0xff5DAE45)),

                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ======================
  // 이미지
  // ======================

  Widget _buildRecipeImage(String? image) {
    if (image == null || image.isEmpty) {
      return Container(
        width: 90,
        height: 90,

        decoration: BoxDecoration(
          color: const Color(0xffF0F7ED),
          borderRadius: BorderRadius.circular(18),
        ),

        child: const Icon(Icons.restaurant, size: 38, color: Color(0xff5DAE45)),
      );
    }

    return ClipRRect(
      borderRadius: BorderRadius.circular(18),

      child: Image.network(
        image,
        width: 90,
        height: 90,
        fit: BoxFit.cover,

        errorBuilder: (context, error, stackTrace) {
          return Container(
            width: 90,
            height: 90,

            color: const Color(0xffF0F7ED),

            child: const Icon(
              Icons.restaurant,
              size: 38,
              color: Color(0xff5DAE45),
            ),
          );
        },
      ),
    );
  }

  // ======================
  // 추천 상태
  // ======================

  Widget _statusBadge(double ratio, List<String> missing) {
    String text;

    Color color;

    if (ratio >= 1.0) {
      text = '바로 만들 수 있어요 ✓';
      color = const Color(0xff5DAE45);
    } else if (ratio >= 0.7) {
      text = '거의 만들 수 있어요';
      color = Colors.orange;
    } else {
      text = '재료가 더 필요해요';
      color = Colors.grey;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),

      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(10),
      ),

      child: Text(
        text,
        style: TextStyle(
          fontSize: 12,
          fontWeight: FontWeight.bold,
          color: color,
        ),
      ),
    );
  }

  // ======================
  // 추천 레시피 없음
  // ======================

  Widget _buildNoRecipe() {
    return Container(
      padding: const EdgeInsets.all(25),

      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
      ),

      child: const Column(
        children: [
          Icon(Icons.search_off, size: 45, color: Colors.grey),

          SizedBox(height: 12),

          Text(
            '추천할 수 있는 레시피가 없어요.',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
        ],
      ),
    );
  }

  Widget _buildCuisineSelector() {
    return Container(
      padding: const EdgeInsets.all(5),

      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xffDCE8D8)),
      ),

      child: Row(
        children: [
          Expanded(
            child: _cuisineButton(title: '🍽️  전체', value: 'all'),
          ),

          const SizedBox(width: 5),

          Expanded(
            child: _cuisineButton(title: '🇰🇷  한식', value: 'korean'),
          ),

          const SizedBox(width: 5),

          Expanded(
            child: _cuisineButton(title: '🌎  외국식', value: 'foreign'),
          ),
        ],
      ),
    );
  }

  Widget _cuisineButton({required String title, required String value}) {
    final isSelected = _selectedCuisine == value;

    return GestureDetector(
      onTap: () {
        if (_selectedCuisine == value) return;

        setState(() {
          _selectedCuisine = value;
        });

        _loadRecipes();
      },

      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),

        padding: const EdgeInsets.symmetric(vertical: 13),

        decoration: BoxDecoration(
          color: isSelected ? const Color(0xff5DAE45) : Colors.transparent,

          borderRadius: BorderRadius.circular(12),
        ),

        child: Center(
          child: Text(
            title,
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.bold,

              color: isSelected ? Colors.white : Colors.grey[700],
            ),
          ),
        ),
      ),
    );
  }
}
