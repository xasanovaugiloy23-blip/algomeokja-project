class AuthService {
  // 현재 로그인한 사용자
  static Map<String, String>? currentUser;

  // 임시 사용자 데이터
  // 나중에는 Flask + DB로 교체합니다.
  static final List<Map<String, String>> users = [];

  // 회원가입
  static bool signup({
    required String name,
    required String email,
    required String password,
  }) {
    // 이미 존재하는 이메일인지 확인
    final exists = users.any((user) => user['email'] == email);

    if (exists) {
      return false;
    }

    final newUser = {'name': name, 'email': email, 'password': password};

    users.add(newUser);

    return true;
  }

  // 로그인
  static bool login({required String email, required String password}) {
    try {
      final user = users.firstWhere(
        (user) => user['email'] == email && user['password'] == password,
      );

      currentUser = user;

      return true;
    } catch (e) {
      return false;
    }
  }

  // 로그아웃
  static void logout() {
    currentUser = null;
  }

  // 로그인 여부
  static bool get isLoggedIn {
    return currentUser != null;
  }

  // 현재 사용자 이름
  static String get userName {
    return currentUser?['name'] ?? '';
  }

  // 현재 사용자 이메일
  static String get userEmail {
    return currentUser?['email'] ?? '';
  }
}
