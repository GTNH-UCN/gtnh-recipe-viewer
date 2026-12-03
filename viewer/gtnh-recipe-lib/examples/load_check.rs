use std::path::PathBuf;
fn main() {
    let path = std::env::args().nth(1).expect("usage: load_check <json>");
    let data = gtnh_recipe_lib::load_file(&PathBuf::from(path));
    println!("total recipes (lib count): {}", data.get_recipe_count());
    for kw in ["钢板", "熔融铁", "电高炉", "生物质", "不锈钢板"] {
        let res = data.search(&kw.to_string());
        println!("search '{}' -> {} hits", kw, res.len());
        if let Some((machine, rec)) = res.first() {
            let outs: Vec<String> = rec.item_outputs.iter().map(|i| i.get_name()).collect();
            println!("   first in [{}] outputs: {:?}", machine, outs);
        }
    }
}
