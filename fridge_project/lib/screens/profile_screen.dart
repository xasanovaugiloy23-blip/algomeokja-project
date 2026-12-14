import 'package:flutter/material.dart';
import '../services/auth_service.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final isLoggedIn = AuthService.isLoggedIn;

    return Scaffold(
      appBar: AppBar(
        title: const Text('프로필', style: TextStyle(fontWeight: FontWeight.bold)),
      ),

      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),

        child: isLoggedIn ? _loggedInView(context) : _loggedOutView(context),
      ),
    );
  }

  Widget _loggedOutView(BuildContext context) {
    return Column(
      children: [
        const SizedBox(height: 50),

        Container(
          width: 100,
          height: 100,

          decoration: const BoxDecoration(
            color: Color(0xffE8F5E3),
            shape: BoxShape.circle,
          ),

          child: const Icon(Icons.person, size: 55, color: Color(0xff5DAE45)),
        ),

        const SizedBox(height: 25),

        const Text(
          '로그인이 필요합니다',
          style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
        ),

        const SizedBox(height: 10),

        const Text(
          '로그인하면 나만의 냉장고와\n'
          '추천 레시피를 관리할 수 있어요.',
          textAlign: TextAlign.center,
          style: TextStyle(color: Colors.grey, height: 1.5),
        ),

        const SizedBox(height: 35),

        SizedBox(
          width: double.infinity,
          height: 55,

          child: ElevatedButton(
            onPressed: () {
              Navigator.pushNamed(context, '/login');
            },

            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xff5DAE45),

              foregroundColor: Colors.white,

              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(15),
              ),
            ),

            child: const Text('로그인', style: TextStyle(fontSize: 17)),
          ),
        ),

        const SizedBox(height: 12),

        SizedBox(
          width: double.infinity,
          height: 55,

          child: OutlinedButton(
            onPressed: () {
              Navigator.pushNamed(context, '/signup');
            },

            child: const Text('회원가입', style: TextStyle(fontSize: 17)),
          ),
        ),
      ],
    );
  }

  Widget _loggedInView(BuildContext context) {
    return Column(
      children: [
        const SizedBox(height: 20),

        const CircleAvatar(
          radius: 50,

          backgroundColor: Color(0xffE8F5E3),

          child: Icon(Icons.person, size: 50, color: Color(0xff5DAE45)),
        ),

        const SizedBox(height: 20),

        Text(
          AuthService.userName,
          style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
        ),

        const SizedBox(height: 5),

        Text(AuthService.userEmail, style: const TextStyle(color: Colors.grey)),

        const SizedBox(height: 40),

        _profileItem(Icons.kitchen, '나의 냉장고'),

        _profileItem(Icons.favorite_border, '저장한 레시피'),

        _profileItem(Icons.history, '최근 본 레시피'),

        _profileItem(Icons.notifications_none, '알림 설정'),

        _profileItem(Icons.settings, '계정 설정'),

        const SizedBox(height: 20),

        SizedBox(
          width: double.infinity,
          height: 50,

          child: OutlinedButton(
            onPressed: () {
              AuthService.logout();

              // 화면을 다시 그리기 위해
              // MainScreen으로 돌아갑니다.
              Navigator.pushReplacementNamed(context, '/home');
            },

            child: const Text('로그아웃'),
          ),
        ),
      ],
    );
  }

  Widget _profileItem(IconData icon, String title) {
    return Container(
      margin: const EdgeInsets.only(bottom: 10),

      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
      ),

      child: Material(
        color: Colors.transparent,
        borderRadius: BorderRadius.circular(16),

        child: ListTile(
          leading: Icon(icon, color: const Color(0xff5DAE45)),

          title: Text(title),

          trailing: const Icon(Icons.chevron_right, color: Colors.grey),

          onTap: () {},
        ),
      ),
    );
  }
}
