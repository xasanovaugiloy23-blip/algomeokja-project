import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

class ApiService {
  static const String baseUrl = 'http://10.0.2.2:5001';

  static const String serverApiKey = 'dev-key';

  // ======================
  // 사진 업로드
  // ======================

  static Future<List<Map<String, dynamic>>> uploadImage(File imageFile) async {
    final uri = Uri.parse('$baseUrl/upload');

    final request = http.MultipartRequest('POST', uri);

    request.headers['Authorization'] = 'Bearer $serverApiKey';

    request.files.add(
      await http.MultipartFile.fromPath('image', imageFile.path),
    );

    final streamedResponse = await request.send();

    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode != 200) {
      throw Exception('사진 업로드 실패: ${response.body}');
    }

    final data = jsonDecode(response.body);

    final ingredients = data['ingredients'];

    if (ingredients is! List) {
      throw Exception('재료 데이터를 받을 수 없습니다.');
    }

    return ingredients.map((item) => Map<String, dynamic>.from(item)).toList();
  }

  // ======================
  // 냉장고 재료 조회
  // ======================

  static Future<List<Map<String, dynamic>>> getIngredients() async {
    final response = await http.get(Uri.parse('$baseUrl/ingredients'));

    if (response.statusCode != 200) {
      throw Exception('냉장고 재료를 불러오지 못했습니다.');
    }

    final data = jsonDecode(response.body);

    return List<Map<String, dynamic>>.from(data);
  }

  // ======================
  // 재료 삭제
  // ======================

  static Future<void> deleteIngredient(int id) async {
    final response = await http.delete(Uri.parse('$baseUrl/ingredients/$id'));

    if (response.statusCode != 200) {
      throw Exception('재료 삭제에 실패했습니다.');
    }
  }

  // ======================
  // 추천 레시피 조회
  // ======================

  static Future<List<Map<String, dynamic>>> getRecommendedRecipes(
    List<String> ingredients, {
    String cuisine = 'all',
  }) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/recipes/recommend'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'ingredients': ingredients, 'cuisine': cuisine}),
    );

    if (response.statusCode != 200) {
      throw Exception('추천 레시피를 불러오지 못했습니다: ${response.body}');
    }

    final data = jsonDecode(response.body);

    final recipes = data['recipes'];

    if (recipes is! List) {
      throw Exception('추천 레시피 데이터가 올바르지 않습니다.');
    }

    return List<Map<String, dynamic>>.from(
      recipes.map((recipe) => Map<String, dynamic>.from(recipe)),
    );
  }

  // ======================
  // ⭐ 레시피 추천
  // ======================

  static Future<List<Map<String, dynamic>>> recommendRecipes(
    List<String> ingredients,
  ) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/recipes/recommend'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'ingredients': ingredients}),
    );

    if (response.statusCode != 200) {
      throw Exception('레시피 추천에 실패했습니다: ${response.body}');
    }

    final data = jsonDecode(response.body);

    final recipes = data['recipes'];

    if (recipes is! List) {
      throw Exception('추천 레시피 데이터를 받을 수 없습니다.');
    }

    return recipes.map((recipe) => Map<String, dynamic>.from(recipe)).toList();
  }

  static Future<String> generateRecipeInstructions(
    String name,
    List<String> ingredients, {
    String language = '한국어',
  }) async {
    final response = await http.post(
      Uri.parse('$baseUrl/api/recipes/instructions'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'name': name,
        'ingredients': ingredients,
        'language': language,
      }),
    );

    if (response.statusCode != 200) {
      throw Exception('AI 조리법 생성 실패: ${response.body}');
    }

    final data = jsonDecode(response.body);

    return data['instructions']?.toString() ?? '';
  }
}
