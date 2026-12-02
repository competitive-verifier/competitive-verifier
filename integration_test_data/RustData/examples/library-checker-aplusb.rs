// competitive-verifier: PROBLEM https://judge.yosupo.jp/problem/aplusb

use input::input;
use competitive_verifier_rust_example::math::aplusb::add;

fn main() {
    input! {
        a: u32,
        b: u32,
    }

    println!("{}", add(a, b));
}
