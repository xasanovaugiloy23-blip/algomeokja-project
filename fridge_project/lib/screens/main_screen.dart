import 'package:flutter/material.dart';

import 'home_screen.dart';
import 'recipe_screen.dart';
import 'fridge_screen.dart';
import 'profile_screen.dart';

import '../widgets/bottom_nav.dart';

class MainScreen extends StatefulWidget {
  const MainScreen({super.key});

  @override
  State<MainScreen> createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  int currentIndex = 0;

  final List<Widget> screens = const [
    HomeScreen(),
    RecipeScreen(),
    FridgeScreen(),
    ProfileScreen(),
  ];

  void changePage(int index) {
    setState(() {
      currentIndex = index;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(index: currentIndex, children: screens),

      bottomNavigationBar: BottomNav(
        currentIndex: currentIndex,
        onTap: changePage,
      ),
    );
  }
}
