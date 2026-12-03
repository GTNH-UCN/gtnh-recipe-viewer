use crate::types::gregtech_machine::GregtechMachine;
use crate::types::gregtech_recipe::GregtechRecipe;
use serde::{Deserialize, Serialize};
use strsim::jaro_winkler;

#[derive(Serialize, Deserialize, Debug)]
pub struct Source {
    #[serde(rename = "type")]
    pub source_type: String,
    #[serde(default)]
    pub recipes: Vec<serde_json::Value>,
    #[serde(default)]
    pub machines: Vec<GregtechMachine>,
}

#[derive(Serialize, Deserialize, Debug)]
pub struct JsonFormat {
    pub sources: Vec<Source>,
}

impl JsonFormat {
    pub fn get_recipe_count(&self) -> usize {
        let mut count = 0;
        for source in &self.sources {
            count += source.recipes.len();
            for machine in &source.machines {
                count += machine.recipes.len();
            }
        }
        count
    }

    pub fn search(&self, keyword: &String) -> Vec<(String, GregtechRecipe)> {
        let mut results = Vec::<(String, GregtechRecipe)>::new();

        const SEARCH_THRESHOLD: f64 = 0.7;

        fn name_matches(name: &str, keyword: &str, keyword_lower: &str) -> bool {
            // Fast path: plain substring match. Covers nearly all real
            // queries (including Chinese names) at a fraction of the cost
            // of a fuzzy comparison over ~200k recipes.
            if name.to_lowercase().contains(keyword_lower) {
                return true;
            }
            jaro_winkler(name, keyword) > SEARCH_THRESHOLD
        }

        fn ingredient_matches(
            unlocalized_name: &Option<String>,
            localized_name: &Option<String>,
            keyword: &str,
            keyword_lower: &str,
        ) -> bool {
            unlocalized_name
                .as_deref()
                .is_some_and(|n| name_matches(n, keyword, keyword_lower))
                || localized_name
                    .as_deref()
                    .is_some_and(|n| name_matches(n, keyword, keyword_lower))
        }

        let keyword_lower = keyword.to_lowercase();

        for source in &self.sources {
            for machine in &source.machines {
                for recipe in &machine.recipes {
                    let found = recipe
                        .item_inputs
                        .iter()
                        .any(|i| ingredient_matches(&i.unlocalized_name, &i.localized_name, keyword, &keyword_lower))
                        || recipe
                            .item_outputs
                            .iter()
                            .any(|i| ingredient_matches(&i.unlocalized_name, &i.localized_name, keyword, &keyword_lower))
                        || recipe
                            .fluid_inputs
                            .iter()
                            .any(|f| ingredient_matches(&f.unlocalized_name, &f.localized_name, keyword, &keyword_lower))
                        || recipe
                            .fluid_outputs
                            .iter()
                            .any(|f| ingredient_matches(&f.unlocalized_name, &f.localized_name, keyword, &keyword_lower));
                    if found {
                        results.push((machine.name.clone(), recipe.clone()))
                    };
                }
            }
        }

        results
    }

}
